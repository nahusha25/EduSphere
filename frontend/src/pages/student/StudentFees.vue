<template>
  <div class="max-w-6xl mx-auto flex flex-col gap-6">
    <div class="print:hidden flex flex-col gap-5">
      <OdooControlPanel
        title="Fees & Payment Receipts"
        breadcrumb="Finance"
        subtitle="View itemized fee invoices, pay pending dues securely, and download official payment receipts."
        :record-count="`${invoices.length} invoice(s)`"
      />

      <div v-if="error" class="rounded-xl bg-rose-50 border border-rose-200 px-4 py-3 text-sm text-rose-700">
        {{ error }}
      </div>
      <div v-if="toast" class="rounded-xl bg-emerald-50 border border-emerald-200 px-4 py-3 text-sm text-emerald-800 flex items-center justify-between">
        <span>{{ toast }}</span>
        <button type="button" @click="toast = ''" class="text-xs font-semibold underline">Dismiss</button>
      </div>

      <!-- KPI Strip -->
      <div class="grid grid-cols-1 sm:grid-cols-3 gap-4">
        <div class="odoo-card border-t-2 border-t-[#714B67] p-4">
          <p class="text-[11px] font-semibold text-gray-500 uppercase tracking-wider">Total Billed</p>
          <p class="mt-1.5 text-2xl font-bold text-gray-900 tabular-nums">₹{{ formatCurrency(summary.total_billed) }}</p>
          <p class="mt-0.5 text-xs text-gray-500">Academic Year 2026–27</p>
        </div>
        <div class="odoo-card border-t-2 border-t-emerald-500 p-4">
          <p class="text-[11px] font-semibold text-emerald-700 uppercase tracking-wider">Total Paid</p>
          <p class="mt-1.5 text-2xl font-bold text-emerald-600 tabular-nums">₹{{ formatCurrency(summary.total_paid) }}</p>
          <p class="mt-0.5 text-xs text-gray-500 tabular-nums">{{ summary.paid_count ?? 0 }} paid invoice(s)</p>
        </div>
        <div class="odoo-card border-t-2 p-4" :class="(summary.outstanding_amount || 0) > 0 ? 'border-t-amber-500' : 'border-t-[#017E84]'">
          <p class="text-[11px] font-semibold uppercase tracking-wider" :class="(summary.outstanding_amount || 0) > 0 ? 'text-amber-700' : 'text-gray-500'">
            Outstanding Balance
          </p>
          <p class="mt-1.5 text-2xl font-bold tabular-nums" :class="(summary.outstanding_amount || 0) > 0 ? 'text-amber-600' : 'text-emerald-600'">
            ₹{{ formatCurrency(summary.outstanding_amount) }}
          </p>
          <p class="mt-0.5 text-xs text-gray-500 tabular-nums">{{ summary.unpaid_count ?? 0 }} unpaid invoice(s)</p>
        </div>
      </div>

      <!-- Invoices List -->
      <div class="bg-white border border-slate-200/80 rounded-xl shadow-sm overflow-hidden">
        <div class="px-5 py-3.5 bg-slate-50 border-b border-slate-200">
          <h3 class="text-sm font-semibold text-slate-900">Fee Invoices</h3>
        </div>
        <div v-if="loading" class="p-8 text-center text-sm text-slate-500">Loading fee invoices...</div>
        <div v-else-if="!invoices.length" class="p-8 text-center text-sm text-slate-500">No fee invoices found.</div>
        <div v-else class="divide-y divide-slate-100">
          <div v-for="inv in invoices" :key="inv.name" class="p-5 flex flex-col gap-3">
            <div class="flex flex-wrap items-center justify-between gap-4">
              <div>
                <div class="flex items-center gap-2.5">
                  <span class="text-sm font-bold text-slate-900">{{ inv.name }}</span>
                  <span class="rounded-full px-2.5 py-0.5 text-[11px] font-semibold" :class="statusClass(inv.status)">
                    {{ inv.status }}
                  </span>
                </div>
                <div class="text-xs text-slate-500 mt-0.5">
                  Posted: {{ inv.posting_date }} · Due: {{ inv.due_date || '—' }}
                  <span v-if="inv.fee_schedule"> · Schedule: {{ inv.fee_schedule }}</span>
                </div>
              </div>

              <div class="flex items-center gap-3 ml-auto">
                <div class="text-right">
                  <div class="text-base font-bold text-slate-900">₹{{ formatCurrency(inv.grand_total) }}</div>
                  <div v-if="inv.outstanding_amount > 0" class="text-[11px] font-semibold text-amber-600">
                    Due: ₹{{ formatCurrency(inv.outstanding_amount) }}
                  </div>
                  <div v-else class="text-[11px] font-semibold text-emerald-600">Fully Paid</div>
                </div>

                <button
                  v-if="inv.outstanding_amount > 0"
                  type="button"
                  @click="openCheckout(inv)"
                  class="odoo-btn-primary"
                >
                  Pay Now
                </button>
                <button
                  v-else
                  type="button"
                  @click="viewReceipt(inv.name)"
                  class="inline-flex items-center gap-1.5 rounded-xl border border-slate-200 bg-white hover:bg-slate-50 px-3.5 py-2 text-xs font-semibold text-slate-700 transition"
                >
                  <Printer class="h-3.5 w-3.5" />
                  Print Receipt
                </button>
                <button
                  type="button"
                  @click="expanded[inv.name] = !expanded[inv.name]"
                  class="rounded-lg p-1.5 text-slate-400 hover:bg-slate-100 hover:text-slate-700"
                >
                  <ChevronDown class="h-4 w-4 transition-transform" :class="{ 'rotate-180': expanded[inv.name] }" />
                </button>
              </div>
            </div>

            <!-- Itemized Breakdown -->
            <div v-if="expanded[inv.name]" class="bg-slate-50 border border-slate-200/80 rounded-lg p-3.5 text-xs">
              <div class="font-semibold uppercase text-[10px] tracking-wider text-slate-500 mb-2">
                Itemized Fee Breakdown
              </div>
              <div class="space-y-1.5">
                <div v-for="(item, idx) in inv.items || []" :key="idx" class="flex justify-between text-slate-700">
                  <span>{{ item.item_name }}</span>
                  <span class="font-semibold text-slate-900">₹{{ formatCurrency(item.amount) }}</span>
                </div>
              </div>
              <div v-if="inv.payments?.length" class="mt-3 pt-2.5 border-t border-slate-200">
                <div class="font-semibold uppercase text-[10px] tracking-wider text-slate-500 mb-1">
                  Linked Payment Entries
                </div>
                <div v-for="pe in inv.payments" :key="pe.name" class="flex justify-between text-emerald-700">
                  <span>{{ pe.name }} ({{ pe.mode_of_payment }} · {{ pe.reference_no }})</span>
                  <span class="font-semibold">₹{{ formatCurrency(pe.allocated_amount) }} on {{ pe.posting_date }}</span>
                </div>
              </div>
            </div>
          </div>
        </div>
      </div>
    </div>

    <!-- Simulated Checkout Modal -->
    <div v-if="checkoutInv" class="fixed inset-0 z-50 bg-slate-900/60 flex items-center justify-center p-4 print:hidden">
      <div class="bg-white rounded-2xl max-w-md w-full p-6 shadow-2xl border border-slate-200">
        <div class="flex items-center justify-between">
          <h3 class="text-base font-bold text-slate-900">Complete Fee Payment</h3>
          <span class="rounded-md bg-indigo-50 px-2.5 py-0.5 text-xs font-semibold text-indigo-700">
            {{ checkoutInv.name }}
          </span>
        </div>

        <div class="mt-4 rounded-xl bg-slate-50 border border-slate-200 p-4 flex items-center justify-between">
          <span class="text-xs font-semibold text-slate-600">Payable Amount</span>
          <span class="text-2xl font-bold text-slate-900">₹{{ formatCurrency(checkoutInv.outstanding_amount) }}</span>
        </div>

        <!-- Payment Method Tabs -->
        <div class="mt-4 grid grid-cols-3 gap-2">
          <button
            v-for="m in ['UPI', 'Card', 'NetBanking']"
            :key="m"
            type="button"
            @click="payMethod = m"
            class="rounded-lg border py-2 text-xs font-semibold transition"
            :class="
              payMethod === m
                ? 'border-[#0f172a] bg-[#0f172a] text-white'
                : 'border-slate-200 bg-white text-slate-700 hover:bg-slate-50'
            "
          >
            {{ m }}
          </button>
        </div>

        <div class="mt-4 space-y-3 text-xs">
          <div v-if="payMethod === 'UPI'">
            <label class="block font-semibold text-slate-600 mb-1">UPI ID</label>
            <input v-model="payDetails.upi" type="text" class="w-full rounded-lg border border-slate-200 px-3 py-2" />
          </div>
          <div v-else-if="payMethod === 'Card'" class="space-y-2.5">
            <div>
              <label class="block font-semibold text-slate-600 mb-1">Card Number</label>
              <input v-model="payDetails.card" type="text" class="w-full rounded-lg border border-slate-200 px-3 py-2" />
            </div>
            <div class="grid grid-cols-2 gap-2">
              <input v-model="payDetails.expiry" type="text" placeholder="MM/YY" class="rounded-lg border border-slate-200 px-3 py-2" />
              <input v-model="payDetails.cvv" type="password" placeholder="CVV" class="rounded-lg border border-slate-200 px-3 py-2" />
            </div>
          </div>
          <div v-else>
            <label class="block font-semibold text-slate-600 mb-1">Select Bank</label>
            <select v-model="payDetails.bank" class="w-full rounded-lg border border-slate-200 px-3 py-2">
              <option>State Bank of India</option>
              <option>HDFC Bank</option>
              <option>ICICI Bank</option>
              <option>Axis Bank</option>
            </select>
          </div>
        </div>

        <div class="mt-6 flex justify-end gap-2.5">
          <button
            type="button"
            :disabled="paying"
            @click="checkoutInv = null"
            class="rounded-lg border border-slate-200 px-4 py-2 text-xs font-semibold text-slate-700"
          >
            Cancel
          </button>
          <button
            type="button"
            :disabled="paying"
            @click="submitCheckout"
            class="rounded-lg bg-emerald-600 hover:bg-emerald-700 disabled:opacity-50 px-5 py-2 text-xs font-semibold text-white shadow-sm"
          >
            {{ paying ? 'Processing Payment...' : `Pay ₹${formatCurrency(checkoutInv.outstanding_amount)}` }}
          </button>
        </div>
      </div>
    </div>

    <!-- Printable Receipt Modal -->
    <FeeReceiptModal :receipt="activeReceipt" @close="activeReceipt = null" />
  </div>
</template>

<script setup>
import { onMounted, reactive, ref } from 'vue'
import { ChevronDown, Printer } from 'lucide-vue-next'
import { portalCall } from '@/lib/api'
import { useAuthStore } from '@/stores/auth'
import FeeReceiptModal from '@/components/FeeReceiptModal.vue'
import OdooControlPanel from '@/components/odoo/OdooControlPanel.vue'

const auth = useAuthStore()
const summary = ref({})
const invoices = ref([])
const loading = ref(true)
const error = ref('')
const toast = ref('')
const expanded = reactive({})

const checkoutInv = ref(null)
const payMethod = ref('UPI')
const payDetails = reactive({
  upi: `${(auth.user?.full_name || 'student').split(' ')[0].toLowerCase()}@upi`,
  card: '4532 •••• •••• 8841',
  expiry: '08/29',
  cvv: '412',
  bank: 'HDFC Bank',
})
const paying = ref(false)
const activeReceipt = ref(null)

function formatCurrency(val) {
  return Number(val || 0).toLocaleString('en-IN')
}

function statusClass(st) {
  if (st === 'Paid') return 'bg-emerald-50 text-emerald-700'
  if (st === 'Overdue') return 'bg-rose-50 text-rose-700'
  return 'bg-amber-50 text-amber-700'
}

async function loadFees() {
  loading.value = true
  error.value = ''
  try {
    const res = await portalCall('get_student_fees')
    summary.value = res.summary || {}
    invoices.value = res.invoices || []
  } catch (err) {
    error.value = err.message || 'Failed to load fees'
  } finally {
    loading.value = false
  }
}

function openCheckout(inv) {
  checkoutInv.value = inv
}

async function submitCheckout() {
  if (!checkoutInv.value) return
  paying.value = true
  error.value = ''
  try {
    const res = await portalCall('pay_student_fee', {
      invoice_name: checkoutInv.value.name,
      payment_method: payMethod.value,
      payment_details: payDetails,
    })
    checkoutInv.value = null
    toast.value = `Payment successful (${res.payment_entry}). Invoice marked Paid.`
    activeReceipt.value = res.receipt
    await loadFees()
  } catch (err) {
    error.value = err.message || 'Payment failed'
  } finally {
    paying.value = false
  }
}

async function viewReceipt(invoiceName) {
  error.value = ''
  try {
    activeReceipt.value = await portalCall('get_fee_receipt', { invoice_name: invoiceName })
  } catch (err) {
    error.value = err.message || 'Failed to load receipt'
  }
}

onMounted(loadFees)
</script>
