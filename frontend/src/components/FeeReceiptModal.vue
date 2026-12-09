<template>
  <div
    v-if="receipt"
    class="fixed inset-0 z-50 bg-slate-900/60 flex items-start justify-center overflow-y-auto p-4 sm:p-8 print:static print:inset-auto print:bg-white print:p-0 print:block"
  >
    <div class="bg-white rounded-2xl max-w-2xl w-full shadow-2xl border border-slate-200 overflow-hidden print:shadow-none print:border-0 print:rounded-none print:max-w-none">
      <!-- Modal Header (hidden on print) -->
      <div class="px-6 py-3.5 bg-[#714B67] text-white flex items-center justify-between print:hidden">
        <span class="text-sm font-semibold">Official Fee Payment Receipt</span>
        <div class="flex items-center gap-2.5">
          <button
            type="button"
            @click="triggerPrint"
            class="inline-flex items-center gap-1.5 rounded-md bg-[#017E84] hover:bg-[#01666B] px-3.5 py-1.5 text-xs font-semibold text-white transition"
          >
            <Printer class="h-3.5 w-3.5" />
            Print / Save PDF
          </button>
          <button
            type="button"
            @click="$emit('close')"
            class="rounded-lg bg-white/10 hover:bg-white/20 px-3 py-1.5 text-xs font-semibold text-white"
          >
            Close
          </button>
        </div>
      </div>

      <!-- Printable Receipt Body -->
      <div class="p-8 text-slate-900 print:p-4">
        <div class="border-b-2 border-slate-900 pb-4 flex items-start justify-between gap-4">
          <div>
            <h1 class="text-xl font-bold tracking-tight uppercase">{{ receipt.institution?.name || 'Demo University' }}</h1>
            <p class="text-[11px] font-semibold uppercase tracking-widest text-slate-500 mt-0.5">
              Official Fee Payment Receipt
            </p>
          </div>
          <span
            class="rounded-full px-3 py-1 text-xs font-bold uppercase tracking-wider"
            :class="receipt.status === 'PAID' ? 'bg-emerald-100 text-emerald-800 border border-emerald-300' : 'bg-amber-100 text-amber-800'"
          >
            {{ receipt.status }}
          </span>
        </div>

        <div class="mt-5 grid grid-cols-2 sm:grid-cols-3 gap-4 bg-slate-50 border border-slate-200 rounded-lg p-4 text-xs">
          <div>
            <div class="text-slate-500 uppercase text-[10px] font-semibold">Receipt / Payment ID</div>
            <div class="font-bold text-slate-900 mt-0.5">{{ receipt.receipt_id }}</div>
          </div>
          <div>
            <div class="text-slate-500 uppercase text-[10px] font-semibold">Invoice ID</div>
            <div class="font-bold text-slate-900 mt-0.5">{{ receipt.invoice_name }}</div>
          </div>
          <div>
            <div class="text-slate-500 uppercase text-[10px] font-semibold">Payment Date</div>
            <div class="font-bold text-slate-900 mt-0.5">{{ receipt.payment_date }}</div>
          </div>
          <div>
            <div class="text-slate-500 uppercase text-[10px] font-semibold">Student Name</div>
            <div class="font-bold text-slate-900 mt-0.5">{{ receipt.student?.name }}</div>
          </div>
          <div>
            <div class="text-slate-500 uppercase text-[10px] font-semibold">Student ID</div>
            <div class="font-bold text-slate-900 mt-0.5">{{ receipt.student?.id }}</div>
          </div>
          <div>
            <div class="text-slate-500 uppercase text-[10px] font-semibold">Program &amp; Section</div>
            <div class="font-bold text-slate-900 mt-0.5">{{ receipt.student?.program }} · {{ receipt.student?.section }}</div>
          </div>
          <div>
            <div class="text-slate-500 uppercase text-[10px] font-semibold">Payment Mode</div>
            <div class="font-bold text-slate-900 mt-0.5">{{ receipt.payment_method }}</div>
          </div>
          <div class="sm:col-span-2">
            <div class="text-slate-500 uppercase text-[10px] font-semibold">Reference No.</div>
            <div class="font-mono font-bold text-slate-900 mt-0.5">{{ receipt.reference_no }}</div>
          </div>
        </div>

        <!-- Itemized Fee Table -->
        <table class="mt-6 w-full text-left text-xs border border-slate-300 border-collapse">
          <thead class="bg-slate-100 text-slate-700 uppercase text-[10px] font-bold">
            <tr>
              <th class="border border-slate-300 px-3 py-2">#</th>
              <th class="border border-slate-300 px-3 py-2">Fee Component</th>
              <th class="border border-slate-300 px-3 py-2 text-right">Amount (INR)</th>
            </tr>
          </thead>
          <tbody>
            <tr v-for="(item, idx) in receipt.items || []" :key="idx">
              <td class="border border-slate-300 px-3 py-2 text-slate-500">{{ idx + 1 }}</td>
              <td class="border border-slate-300 px-3 py-2 font-semibold">{{ item.item_name }}</td>
              <td class="border border-slate-300 px-3 py-2 text-right">₹{{ formatCurrency(item.amount) }}</td>
            </tr>
          </tbody>
          <tfoot>
            <tr class="bg-slate-50 font-bold">
              <td colspan="2" class="border border-slate-300 px-3 py-2 text-right">Total Billed</td>
              <td class="border border-slate-300 px-3 py-2 text-right">₹{{ formatCurrency(receipt.grand_total) }}</td>
            </tr>
            <tr class="bg-emerald-50 font-bold text-emerald-900">
              <td colspan="2" class="border border-slate-300 px-3 py-2 text-right">Amount Paid</td>
              <td class="border border-slate-300 px-3 py-2 text-right">₹{{ formatCurrency(receipt.amount_paid) }}</td>
            </tr>
          </tfoot>
        </table>

        <div class="mt-8 pt-4 border-t border-slate-200 flex items-center justify-between text-[11px] text-slate-500">
          <span>This is a computer-generated receipt and does not require a physical signature.</span>
          <span>{{ receipt.institution?.academic_year }} · {{ receipt.institution?.academic_term_label }}</span>
        </div>
      </div>
    </div>
  </div>
</template>

<script setup>
import { Printer } from 'lucide-vue-next'

defineProps({
  receipt: { type: Object, default: null },
})
defineEmits(['close'])

function formatCurrency(val) {
  return Number(val || 0).toLocaleString('en-IN')
}

function triggerPrint() {
  window.print()
}
</script>
