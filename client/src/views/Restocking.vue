<template>
  <div class="restocking">
    <div class="page-header">
      <h2>{{ t('restocking.title') }}</h2>
      <p>{{ t('restocking.description') }}</p>
    </div>

    <div v-if="loading" class="loading">{{ t('common.loading') }}</div>
    <div v-else-if="error" class="error">{{ error }}</div>
    <div v-else>
      <div class="card budget-card">
        <div class="budget-header">
          <label for="budget-slider" class="budget-label">{{ t('restocking.budget') }}</label>
          <span class="budget-value">{{ formatCurrency(budget, currentCurrency) }}</span>
        </div>
        <input
          id="budget-slider"
          v-model.number="budget"
          type="range"
          min="0"
          max="500000"
          step="5000"
          class="budget-slider"
        />
        <div class="budget-scale">
          <span>{{ formatCurrency(0, currentCurrency) }}</span>
          <span>{{ formatCurrency(500000, currentCurrency) }}</span>
        </div>
      </div>

      <div class="summary-grid">
        <div class="stat-card info">
          <div class="stat-label">{{ t('restocking.totalCost') }}</div>
          <div class="stat-value">{{ formatCurrency(totalCost, currentCurrency) }}</div>
        </div>
        <div class="stat-card success">
          <div class="stat-label">{{ t('restocking.remainingBudget') }}</div>
          <div class="stat-value">{{ formatCurrency(remainingBudget, currentCurrency) }}</div>
        </div>
        <div class="stat-card warning">
          <div class="stat-label">{{ t('restocking.longestLeadTime') }}</div>
          <div class="stat-value">{{ t('restocking.days', { count: longestLeadTime }) }}</div>
        </div>
      </div>

      <div v-if="orderSuccess" class="message success-message">{{ orderSuccess }}</div>
      <div v-if="orderError" class="message error-message">{{ orderError }}</div>

      <div class="card">
        <div class="card-header">
          <h3 class="card-title">{{ t('restocking.recommendations') }} ({{ rows.length }})</h3>
          <button class="place-order-btn" :disabled="rows.length === 0 || submitting" @click="placeOrder">
            {{ submitting ? t('restocking.placing') : t('restocking.placeOrder') }}
          </button>
        </div>
        <div v-if="rows.length === 0" class="empty-state">{{ t('restocking.noRecommendations') }}</div>
        <div v-else class="table-container">
          <table>
            <thead>
              <tr>
                <th>{{ t('restocking.table.sku') }}</th>
                <th>{{ t('restocking.table.itemName') }}</th>
                <th>{{ t('restocking.table.trend') }}</th>
                <th>{{ t('restocking.table.quantity') }}</th>
                <th>{{ t('restocking.table.unitCost') }}</th>
                <th>{{ t('restocking.table.lineCost') }}</th>
                <th>{{ t('restocking.table.leadTime') }}</th>
              </tr>
            </thead>
            <tbody>
              <tr v-for="row in rows" :key="row.sku">
                <td><strong>{{ row.sku }}</strong></td>
                <td>{{ translateProductName(row.name) }}</td>
                <td>
                  <span :class="['badge', row.trend]">{{ t(`trends.${row.trend}`) }}</span>
                </td>
                <td>
                  <input
                    type="number"
                    class="qty-input"
                    min="1"
                    :max="row.maxQty"
                    :value="row.quantity"
                    @change="onQuantityChange(row, $event)"
                  />
                </td>
                <td>{{ formatCurrencyWithDecimals(row.unitCost, currentCurrency, 2) }}</td>
                <td><strong>{{ formatCurrencyWithDecimals(row.lineCost, currentCurrency, 2) }}</strong></td>
                <td>{{ row.leadTime }}</td>
              </tr>
            </tbody>
          </table>
        </div>
      </div>
    </div>
  </div>
</template>

<script setup>
import { ref, computed, watch, onMounted } from 'vue'
import { api } from '../api'
import { useI18n } from '../composables/useI18n'
import { formatCurrency, formatCurrencyWithDecimals } from '../utils/currency'

const { t, currentCurrency, currentLocale, translateProductName } = useI18n()

const loading = ref(true)
const error = ref(null)
const forecasts = ref([])
const budget = ref(100000)
// User-edited quantities keyed by sku; cleared whenever the budget changes
const overrides = ref({})
const submitting = ref(false)
const orderSuccess = ref('')
const orderError = ref('')

const trendRank = { increasing: 0, stable: 1 }

// Priority fill: rank candidates, then add whole items while they fit the remaining budget
const recommendations = computed(() => {
  const candidates = forecasts.value
    .filter(f => f.trend !== 'decreasing' && f.unit_cost > 0)
    .map(f => ({
      sku: f.item_sku,
      name: f.item_name,
      trend: f.trend,
      unitCost: f.unit_cost,
      leadTime: f.lead_time_days,
      gap: f.forecasted_demand - f.current_demand,
      suggested: Math.max(f.forecasted_demand - f.current_demand, 1)
    }))
    .sort((a, b) => (trendRank[a.trend] - trendRank[b.trend]) || (b.gap - a.gap))

  let remaining = budget.value
  const picked = []
  for (const c of candidates) {
    const cost = c.suggested * c.unitCost
    if (cost <= remaining) {
      picked.push(c)
      remaining -= cost
    }
  }
  return picked
})

const rows = computed(() => {
  const withQty = recommendations.value.map(r => {
    const quantity = overrides.value[r.sku] ?? r.suggested
    return { ...r, quantity, lineCost: quantity * r.unitCost }
  })
  const total = withQty.reduce((sum, r) => sum + r.lineCost, 0)
  return withQty.map(r => {
    // Max quantity = what this line can hold given the budget left by all other lines
    const budgetForLine = budget.value - (total - r.lineCost)
    return { ...r, maxQty: Math.max(Math.floor(budgetForLine / r.unitCost + 1e-9), 1) }
  })
})

const totalCost = computed(() => rows.value.reduce((sum, r) => sum + r.lineCost, 0))
const remainingBudget = computed(() => budget.value - totalCost.value)
const longestLeadTime = computed(() => Math.max(0, ...rows.value.map(r => r.leadTime)))

const onQuantityChange = (row, event) => {
  const parsed = Math.floor(Number(event.target.value))
  const value = Number.isFinite(parsed) ? parsed : row.quantity
  const clamped = Math.min(Math.max(value, 1), row.maxQty)
  overrides.value = { ...overrides.value, [row.sku]: clamped }
  // Keep the input in sync even if the clamped value equals the previous state
  event.target.value = clamped
}

watch(budget, () => {
  overrides.value = {}
  orderSuccess.value = ''
  orderError.value = ''
})

const formatDate = (dateString) => {
  const date = new Date(dateString)
  if (isNaN(date.getTime())) return dateString
  return date.toLocaleDateString(currentLocale.value === 'ja' ? 'ja-JP' : 'en-US', {
    year: 'numeric',
    month: 'short',
    day: 'numeric'
  })
}

const loadForecasts = async () => {
  try {
    loading.value = true
    error.value = null
    forecasts.value = await api.getDemandForecasts()
  } catch (err) {
    error.value = 'Failed to load demand forecasts: ' + err.message
  } finally {
    loading.value = false
  }
}

const placeOrder = async () => {
  if (rows.value.length === 0) return
  submitting.value = true
  orderSuccess.value = ''
  orderError.value = ''
  try {
    const order = await api.createRestockingOrder({
      items: rows.value.map(r => ({ sku: r.sku, quantity: r.quantity })),
      budget: budget.value
    })
    // Refresh state so the next plan starts from the latest forecasts
    overrides.value = {}
    await loadForecasts()
    orderSuccess.value = t('restocking.success', {
      orderNumber: order.order_number,
      date: formatDate(order.expected_delivery)
    })
  } catch (err) {
    orderError.value = err.response?.data?.detail || t('restocking.failed')
  } finally {
    submitting.value = false
  }
}

onMounted(loadForecasts)
</script>

<style scoped>
.budget-card {
  padding: 1.5rem;
  margin-bottom: 1.5rem;
}

.budget-header {
  display: flex;
  justify-content: space-between;
  align-items: baseline;
  margin-bottom: 1rem;
}

.budget-label {
  font-size: 0.875rem;
  font-weight: 600;
  color: #64748b;
  text-transform: uppercase;
  letter-spacing: 0.05em;
}

.budget-value {
  font-size: 1.5rem;
  font-weight: 700;
  color: #0f172a;
}

.budget-slider {
  width: 100%;
  accent-color: #0f172a;
}

.budget-scale {
  display: flex;
  justify-content: space-between;
  font-size: 0.813rem;
  color: #64748b;
  margin-top: 0.25rem;
}

.summary-grid {
  display: grid;
  grid-template-columns: repeat(auto-fit, minmax(220px, 1fr));
  gap: 1.5rem;
  margin-bottom: 1.5rem;
}

.message {
  padding: 0.75rem 1rem;
  border-radius: 8px;
  margin-bottom: 1.5rem;
  font-size: 0.875rem;
  font-weight: 500;
}

.success-message {
  background: #d1fae5;
  color: #065f46;
  border: 1px solid #a7f3d0;
}

.error-message {
  background: #fee2e2;
  color: #991b1b;
  border: 1px solid #fecaca;
}

.place-order-btn {
  background: #0f172a;
  color: white;
  border: none;
  border-radius: 6px;
  padding: 0.5rem 1.25rem;
  font-size: 0.875rem;
  font-weight: 600;
  cursor: pointer;
  transition: background 0.2s;
}

.place-order-btn:hover:not(:disabled) {
  background: #1e293b;
}

.place-order-btn:disabled {
  background: #cbd5e1;
  cursor: not-allowed;
}

.qty-input {
  width: 90px;
  padding: 0.375rem 0.5rem;
  border: 1px solid #e2e8f0;
  border-radius: 6px;
  font-size: 0.875rem;
  color: #0f172a;
}

.empty-state {
  padding: 2rem;
  text-align: center;
  color: #64748b;
}
</style>
