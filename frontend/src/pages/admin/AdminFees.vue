<template>
  <div class="max-w-7xl mx-auto flex flex-col gap-5">
    <div class="print:hidden flex flex-col gap-4">
      <OdooControlPanel
        title="Fees & Finance Console"
        breadcrumb="Accounting"
        subtitle="Monitor fee collections, record payments, configure Fee Structures, and generate invoices."
        :searchable="activeTab === 'invoices' || activeTab === 'students'"
        v-model:search="filters.search"
        search-placeholder="Search student name, ID, or invoice..."
        :record-count="
          activeTab === 'invoices'
            ? `${(overview.invoices || []).length} invoice(s)`
            : activeTab === 'students'
            ? `${filteredStudents.length} student(s)`
            : null
        "
        @update:search="loadOverview"
      >
        <template v-if="activeTab === 'invoices' || activeTab === 'students'" #filters>
          <select
            v-if="activeTab === 'invoices'"
            v-model="filters.status"
            @change="loadOverview"
            class="odoo-input !w-auto !py-1 !text-xs"
          >
            <option value="All">All Statuses</option>
            <option value="Paid">Paid</option>
            <option value="Pending">Pending</option>
            <option value="Overdue">Overdue</option>
          </select>
          <select
            v-else
            v-model="studentStatusFilter"
            class="odoo-input !w-auto !py-1 !text-xs"
          >
            <option value="All">All Students</option>
            <option value="Paid">Paid Only</option>
            <option value="Not Paid">Not Paid / Overdue</option>
            <option value="Overdue">Overdue Only</option>
          </select>
          <select v-model="filters.program" @change="loadOverview" class="odoo-input !w-auto !py-1 !text-xs">
            <option value="All">All Programs</option>
            <option v-for="p in setup.programs || []" :key="p.name" :value="p.name">{{ p.program_name }}</option>
          </select>
          <select v-model="filters.student_group" @change="loadOverview" class="odoo-input !w-auto !py-1 !text-xs">
            <option value="All">All Sections</option>
            <option v-for="s in setup.sections || []" :key="s.name" :value="s.name">{{ s.student_group_name }}</option>
          </select>
        </template>

        <template #bottom>
          <div class="flex flex-wrap items-center gap-1.5">
            <button
              v-for="tab in tabs"
              :key="tab.id"
              type="button"
              @click="activeTab = tab.id"
              class="rounded-md px-3 py-1.5 text-xs font-medium border transition"
              :class="
                activeTab === tab.id
                  ? 'bg-[#714B67] text-white border-[#714B67]'
                  : 'bg-[#F8F9FA] text-gray-600 border-[#DEE2E6] hover:bg-gray-100'
              "
            >
              {{ tab.label }}
            </button>
          </div>
        </template>
      </OdooControlPanel>

      <div v-if="error" class="rounded-xl bg-rose-50 border border-rose-200 px-4 py-3 text-sm text-rose-700">
        {{ error }}
      </div>
      <div v-if="toast" class="rounded-xl bg-emerald-50 border border-emerald-200 px-4 py-3 text-sm text-emerald-800 flex items-center justify-between">
        <span>{{ toast }}</span>
        <button type="button" @click="toast = ''" class="text-xs font-semibold underline">Dismiss</button>
      </div>

      <!-- TAB 1: INVOICES & COLLECTIONS -->
      <div v-if="activeTab === 'invoices'" class="flex flex-col gap-4">
        <div class="grid grid-cols-2 lg:grid-cols-5 gap-3.5">
          <div class="odoo-card border-t-2 border-t-[#714B67] p-4">
            <p class="text-[11px] font-semibold text-gray-500 uppercase">Total Billed</p>
            <p class="mt-1.5 text-xl font-bold text-gray-900 tabular-nums">₹{{ formatCurrency(overview.kpis?.total_billed) }}</p>
            <p class="mt-0.5 text-[11px] text-gray-500 tabular-nums">{{ overview.kpis?.total_invoices ?? 0 }} invoices</p>
          </div>
          <div class="odoo-card border-t-2 border-t-emerald-500 p-4">
            <p class="text-[11px] font-semibold text-emerald-700 uppercase">Collected</p>
            <p class="mt-1.5 text-xl font-bold text-emerald-600 tabular-nums">₹{{ formatCurrency(overview.kpis?.total_collected) }}</p>
            <p class="mt-0.5 text-[11px] text-gray-500 tabular-nums">{{ overview.kpis?.paid_count ?? 0 }} paid</p>
          </div>
          <div class="odoo-card border-t-2 border-t-amber-500 p-4">
            <p class="text-[11px] font-semibold text-amber-700 uppercase">Pending</p>
            <p class="mt-1.5 text-xl font-bold text-amber-600 tabular-nums">₹{{ formatCurrency(overview.kpis?.total_pending) }}</p>
            <p class="mt-0.5 text-[11px] text-gray-500 tabular-nums">{{ overview.kpis?.pending_count ?? 0 }} pending</p>
          </div>
          <div class="odoo-card border-t-2 border-t-rose-500 p-4">
            <p class="text-[11px] font-semibold text-rose-700 uppercase">Overdue</p>
            <p class="mt-1.5 text-xl font-bold text-rose-600 tabular-nums">₹{{ formatCurrency(overview.kpis?.total_overdue) }}</p>
            <p class="mt-0.5 text-[11px] text-gray-500 tabular-nums">{{ overview.kpis?.overdue_count ?? 0 }} overdue</p>
          </div>
          <div class="odoo-card border-t-2 border-t-[#017E84] p-4">
            <p class="text-[11px] font-semibold text-[#017E84] uppercase">Collection %</p>
            <p class="mt-1.5 text-xl font-bold text-[#017E84] tabular-nums">{{ overview.kpis?.collection_pct ?? 0 }}%</p>
            <p class="mt-0.5 text-[11px] text-gray-500">Campus realization</p>
          </div>
        </div>

        <!-- Invoices Table -->
        <div class="odoo-card overflow-hidden">
          <div class="overflow-x-auto">
            <table class="odoo-table">
              <thead>
                <tr>
                  <th>Invoice</th>
                  <th>Student</th>
                  <th>Section</th>
                  <th>Due Date</th>
                  <th class="text-right">Amount</th>
                  <th class="text-center">Status</th>
                  <th class="text-right">Actions</th>
                </tr>
              </thead>
              <tbody>
                <tr v-if="!(overview.invoices || []).length">
                  <td colspan="7" class="py-8 text-center text-xs text-gray-500">No invoices match the current filter.</td>
                </tr>
                <tr v-for="inv in overview.invoices || []" :key="inv.name">
                  <td>
                    <div class="font-semibold text-gray-900">{{ inv.name }}</div>
                    <div class="text-[11px] text-gray-400 tabular-nums">{{ inv.posting_date }}</div>
                  </td>
                  <td>
                    <div class="font-semibold text-gray-900">{{ inv.student_name }}</div>
                    <div class="text-[11px] text-gray-400 font-mono">{{ inv.student }}</div>
                  </td>
                  <td class="text-xs text-gray-700">{{ inv.section || inv.program }}</td>
                  <td class="text-xs text-gray-700 tabular-nums">{{ inv.due_date }}</td>
                  <td class="text-right tabular-nums">
                    <div class="font-bold text-gray-900">₹{{ formatCurrency(inv.grand_total) }}</div>
                    <div v-if="inv.outstanding_amount > 0" class="text-[11px] text-rose-600">
                      Due: ₹{{ formatCurrency(inv.outstanding_amount) }}
                    </div>
                  </td>
                  <td class="text-center">
                    <span class="odoo-pill" :class="statusClass(inv.status)">
                      {{ inv.status }}
                    </span>
                  </td>
                  <td class="text-right">
                    <div class="inline-flex items-center gap-1.5">
                      <button
                        v-if="inv.outstanding_amount > 0"
                        type="button"
                        @click="openRecordPayment(inv)"
                        class="odoo-btn-primary !py-1 !px-2.5 !text-[11px]"
                      >
                        Record Payment
                      </button>
                      <button
                        v-else
                        type="button"
                        @click="openReceipt(inv.name)"
                        class="rounded-md border border-slate-200 px-2.5 py-1 text-[11px] font-semibold text-slate-700 hover:bg-slate-50"
                      >
                        Receipt
                      </button>
                      <a
                        :href="`/desk/sales-invoice/${inv.name}`"
                        target="_blank"
                        class="rounded-md border border-slate-200 px-2.5 py-1 text-[11px] font-semibold text-slate-700 hover:bg-slate-50"
                      >
                        Desk ↗
                      </a>
                    </div>
                  </td>
                </tr>
              </tbody>
            </table>
          </div>
        </div>
      </div>

      <!-- TAB 2: PAID / NOT PAID STUDENTS -->
      <div v-if="activeTab === 'students'" class="flex flex-col gap-4">
        <div class="grid grid-cols-1 sm:grid-cols-3 gap-3.5">
          <button
            type="button"
            @click="studentStatusFilter = 'All'"
            class="odoo-card border-t-2 border-t-[#714B67] p-4 text-left hover:shadow-md transition"
            :class="studentStatusFilter === 'All' ? 'ring-2 ring-[#714B67]/25' : ''"
          >
            <p class="text-[11px] font-semibold text-gray-500 uppercase">Total Students</p>
            <p class="mt-1.5 text-2xl font-bold text-gray-900 tabular-nums">{{ (overview.students || []).length }}</p>
            <p class="mt-0.5 text-[11px] text-gray-500">Click to show all</p>
          </button>
          <button
            type="button"
            @click="studentStatusFilter = 'Paid'"
            class="odoo-card border-t-2 border-t-emerald-500 p-4 text-left hover:shadow-md transition"
            :class="studentStatusFilter === 'Paid' ? 'ring-2 ring-emerald-500/30' : ''"
          >
            <p class="text-[11px] font-semibold text-emerald-700 uppercase">Paid Students</p>
            <p class="mt-1.5 text-2xl font-bold text-emerald-600 tabular-nums">{{ overview.kpis?.paid_students_count ?? 0 }}</p>
            <p class="mt-0.5 text-[11px] text-gray-500">Zero balance remaining</p>
          </button>
          <button
            type="button"
            @click="studentStatusFilter = 'Not Paid'"
            class="odoo-card border-t-2 border-t-rose-500 p-4 text-left hover:shadow-md transition"
            :class="studentStatusFilter === 'Not Paid' ? 'ring-2 ring-rose-500/30' : ''"
          >
            <p class="text-[11px] font-semibold text-rose-700 uppercase">Not Paid Students</p>
            <p class="mt-1.5 text-2xl font-bold text-rose-600 tabular-nums">{{ overview.kpis?.unpaid_students_count ?? 0 }}</p>
            <p class="mt-0.5 text-[11px] text-gray-500">Pending or overdue fees</p>
          </button>
        </div>

        <div class="odoo-card overflow-hidden">
          <div class="overflow-x-auto">
            <table class="odoo-table">
              <thead>
                <tr>
                  <th>Student</th>
                  <th>Program / Section</th>
                  <th class="text-right">Total Billed</th>
                  <th class="text-right">Paid</th>
                  <th class="text-right">Balance Due</th>
                  <th class="text-center">Fee Status</th>
                  <th class="text-right">Action</th>
                </tr>
              </thead>
              <tbody>
                <tr v-if="!filteredStudents.length">
                  <td colspan="7" class="py-8 text-center text-xs text-gray-500">No students match the current filter.</td>
                </tr>
                <tr v-for="st in filteredStudents" :key="st.student">
                  <td>
                    <div class="font-semibold text-gray-900">{{ st.student_name }}</div>
                    <div class="text-[11px] text-gray-400 font-mono">{{ st.student }}</div>
                  </td>
                  <td class="text-xs text-gray-700">{{ st.section || st.program || '—' }}</td>
                  <td class="text-right text-xs font-medium text-gray-700 tabular-nums">₹{{ formatCurrency(st.total_billed) }}</td>
                  <td class="text-right text-xs font-semibold text-emerald-700 tabular-nums">₹{{ formatCurrency(st.paid_amount) }}</td>
                  <td class="text-right text-xs font-bold tabular-nums" :class="st.outstanding_amount > 0 ? 'text-rose-600' : 'text-gray-400'">
                    ₹{{ formatCurrency(st.outstanding_amount) }}
                  </td>
                  <td class="text-center">
                    <span class="odoo-pill" :class="studentFeeClass(st.fee_status)">
                      {{ st.fee_status }}
                    </span>
                  </td>
                  <td class="text-right">
                    <button
                      v-if="st.outstanding_amount > 0 && st.latest_invoice"
                      type="button"
                      @click="openRecordPayment({ name: st.latest_invoice, student_name: st.student_name, outstanding_amount: st.outstanding_amount })"
                      class="odoo-btn-primary !py-1 !px-2.5 !text-[11px]"
                    >
                      Record Payment
                    </button>
                    <button
                      v-else-if="st.latest_invoice"
                      type="button"
                      @click="openReceipt(st.latest_invoice)"
                      class="rounded-md border border-slate-200 px-2.5 py-1 text-[11px] font-semibold text-slate-700 hover:bg-slate-50"
                    >
                      Receipt
                    </button>
                    <span v-else class="text-[11px] text-gray-400">—</span>
                  </td>
                </tr>
              </tbody>
            </table>
          </div>
        </div>
      </div>

      <!-- TAB 3: FEE STRUCTURES & CATEGORIES -->
      <div v-if="activeTab === 'structures'" class="grid grid-cols-1 lg:grid-cols-12 gap-5">
        <div class="lg:col-span-8 bg-white border border-slate-200/80 rounded-xl shadow-sm overflow-hidden">
          <div class="px-5 py-3.5 bg-slate-50 border-b border-slate-200 flex items-center justify-between">
            <h3 class="text-sm font-semibold text-slate-900">Fee Structures</h3>
            <button
              type="button"
              @click="openStructureModal"
              class="rounded-lg bg-[#0f172a] px-3 py-1.5 text-xs font-semibold text-white hover:bg-slate-800"
            >
              + New Fee Structure
            </button>
          </div>
          <div class="divide-y divide-slate-100">
            <div v-for="fs in setup.fee_structures || []" :key="fs.name" class="p-5">
              <div class="flex items-center justify-between gap-3">
                <div>
                  <div class="text-sm font-bold text-slate-900">{{ fs.name }} · {{ fs.program }}</div>
                  <div class="text-xs text-slate-500">{{ fs.academic_year }} · {{ fs.academic_term || 'Full Year' }}</div>
                </div>
                <div class="flex items-center gap-3">
                  <span class="text-base font-bold text-slate-900">₹{{ formatCurrency(fs.total_amount) }}</span>
                  <a :href="`/desk/fee-structure/${fs.name}`" target="_blank" class="rounded-md border border-slate-200 px-2.5 py-1 text-[11px] font-semibold text-slate-700">
                    Desk ↗
                  </a>
                </div>
              </div>
              <div class="mt-3 flex flex-wrap gap-2">
                <span v-for="(c, idx) in fs.components || []" :key="idx" class="rounded-md bg-slate-100 px-2.5 py-1 text-xs font-medium text-slate-700">
                  {{ c.fees_category }}: <strong>₹{{ formatCurrency(c.amount) }}</strong>
                </span>
              </div>
            </div>
          </div>
        </div>

        <div class="lg:col-span-4 bg-white border border-slate-200/80 rounded-xl shadow-sm overflow-hidden h-fit">
          <div class="px-5 py-3.5 bg-slate-50 border-b border-slate-200 flex items-center justify-between">
            <h3 class="text-sm font-semibold text-slate-900">Fee Categories</h3>
            <a href="/desk/fee-category" target="_blank" class="text-[11px] font-semibold text-indigo-600 hover:underline">Desk ↗</a>
          </div>
          <div class="p-4 flex gap-2 border-b border-slate-100">
            <input v-model="newCategoryName" type="text" placeholder="e.g., Sports Fee" class="flex-1 rounded-lg border border-slate-200 px-3 py-1.5 text-xs" />
            <button type="button" @click="addCategory" class="rounded-lg bg-[#0f172a] px-3 py-1.5 text-xs font-semibold text-white">Add</button>
          </div>
          <div class="p-4 flex flex-wrap gap-2">
            <span v-for="cat in setup.fee_categories || []" :key="cat.name" class="rounded-lg bg-indigo-50 text-indigo-800 px-2.5 py-1 text-xs font-semibold">
              {{ cat.category_name }}
            </span>
          </div>
        </div>
      </div>

      <!-- TAB 3: GENERATE SECTION FEES -->
      <div v-if="activeTab === 'schedule'" class="grid grid-cols-1 lg:grid-cols-12 gap-5">
        <div class="lg:col-span-5 bg-white border border-slate-200/80 rounded-xl p-5 shadow-sm h-fit">
          <h3 class="text-sm font-bold text-slate-900 mb-3">Generate Section Fees (Fee Schedule)</h3>
          <div class="space-y-3 text-xs">
            <div>
              <label class="block font-semibold text-slate-600 mb-1">Fee Structure *</label>
              <select v-model="schedForm.fee_structure" class="w-full rounded-lg border border-slate-200 px-3 py-2">
                <option v-for="fs in setup.fee_structures || []" :key="fs.name" :value="fs.name">
                  {{ fs.name }} ({{ fs.program }} · ₹{{ formatCurrency(fs.total_amount) }})
                </option>
              </select>
            </div>
            <div>
              <label class="block font-semibold text-slate-600 mb-1">Target Section *</label>
              <select v-model="schedForm.student_group" class="w-full rounded-lg border border-slate-200 px-3 py-2">
                <option v-for="s in setup.sections || []" :key="s.name" :value="s.name">
                  {{ s.student_group_name }} ({{ s.program }})
                </option>
              </select>
            </div>
            <div>
              <label class="block font-semibold text-slate-600 mb-1">Due Date *</label>
              <input v-model="schedForm.due_date" type="date" class="w-full rounded-lg border border-slate-200 px-3 py-2" />
            </div>
            <button
              type="button"
              :disabled="generating"
              @click="generateSectionFees"
              class="w-full rounded-xl bg-[#0f172a] hover:bg-slate-800 disabled:opacity-50 py-2.5 text-xs font-semibold text-white"
            >
              {{ generating ? 'Generating Invoices...' : 'Submit Fee Schedule & Generate Invoices' }}
            </button>
          </div>
        </div>

        <div class="lg:col-span-7 bg-white border border-slate-200/80 rounded-xl shadow-sm overflow-hidden">
          <div class="px-5 py-3.5 bg-slate-50 border-b border-slate-200">
            <h3 class="text-sm font-semibold text-slate-900">Recent Fee Schedules</h3>
          </div>
          <div class="divide-y divide-slate-100">
            <div v-for="fsc in setup.fee_schedules || []" :key="fsc.name" class="px-5 py-3.5 flex items-center justify-between gap-3">
              <div>
                <div class="text-sm font-semibold text-slate-900">{{ fsc.name }} · {{ fsc.program }}</div>
                <div class="text-xs text-slate-500">
                  Sections: {{ (fsc.student_groups || []).map(g => g.student_group).join(', ') }} · Due: {{ fsc.due_date }}
                </div>
              </div>
              <div class="flex items-center gap-2.5">
                <span class="rounded-full bg-emerald-50 text-emerald-700 px-2.5 py-0.5 text-[11px] font-semibold">{{ fsc.status }}</span>
                <a :href="`/desk/fee-schedule/${fsc.name}`" target="_blank" class="rounded-md border border-slate-200 px-2.5 py-1 text-[11px] font-semibold text-slate-700">
                  Desk ↗
                </a>
              </div>
            </div>
          </div>
        </div>
      </div>
    </div>

    <!-- Record Payment Modal -->
    <div v-if="paymentInv" class="fixed inset-0 z-50 bg-slate-900/50 flex items-center justify-center p-4 print:hidden">
      <div class="bg-white rounded-2xl max-w-md w-full p-6 shadow-xl border border-slate-200">
        <h3 class="text-base font-bold text-slate-900">Record Payment ({{ paymentInv.name }})</h3>
        <p class="text-xs text-slate-500 mt-1">{{ paymentInv.student_name }} · Outstanding: ₹{{ formatCurrency(paymentInv.outstanding_amount) }}</p>
        <div class="mt-4 space-y-3 text-xs">
          <div>
            <label class="block font-semibold text-slate-600 mb-1">Payment Mode</label>
            <select v-model="payForm.payment_method" class="w-full rounded-lg border border-slate-200 px-3 py-2">
              <option value="Cash">Cash</option>
              <option value="UPI">UPI</option>
              <option value="Bank Transfer">Bank Transfer</option>
              <option value="Card">Card</option>
            </select>
          </div>
          <div>
            <label class="block font-semibold text-slate-600 mb-1">Reference No.</label>
            <input v-model="payForm.reference_no" type="text" placeholder="Auto-generated if blank" class="w-full rounded-lg border border-slate-200 px-3 py-2" />
          </div>
        </div>
        <div class="mt-5 flex justify-end gap-2">
          <button type="button" @click="paymentInv = null" class="rounded-lg border border-slate-200 px-4 py-2 text-xs font-semibold text-slate-700">Cancel</button>
          <button type="button" :disabled="recordingPay" @click="submitRecordPayment" class="rounded-lg bg-emerald-600 hover:bg-emerald-700 px-4 py-2 text-xs font-semibold text-white">
            {{ recordingPay ? 'Recording...' : 'Submit Payment Entry' }}
          </button>
        </div>
      </div>
    </div>

    <!-- New Fee Structure Modal -->
    <div v-if="showStructureModal" class="fixed inset-0 z-50 bg-slate-900/50 flex items-center justify-center p-4 print:hidden">
      <div class="bg-white rounded-2xl max-w-lg w-full p-6 shadow-xl border border-slate-200">
        <h3 class="text-base font-bold text-slate-900">New Fee Structure</h3>
        <div class="mt-4 space-y-3 text-xs">
          <div class="grid grid-cols-2 gap-3">
            <div>
              <label class="block font-semibold text-slate-600 mb-1">Program *</label>
              <select v-model="structForm.program" class="w-full rounded-lg border border-slate-200 px-3 py-2">
                <option v-for="p in setup.programs || []" :key="p.name" :value="p.name">{{ p.program_name }}</option>
              </select>
            </div>
            <div>
              <label class="block font-semibold text-slate-600 mb-1">Academic Year *</label>
              <select v-model="structForm.academic_year" class="w-full rounded-lg border border-slate-200 px-3 py-2">
                <option v-for="y in setup.academic_years || []" :key="y.name" :value="y.name">{{ y.name }}</option>
              </select>
            </div>
          </div>
          <div class="flex items-center justify-between pt-2">
            <span class="font-bold text-slate-700">Fee Components</span>
            <button type="button" @click="structForm.components.push({ fees_category: '', amount: 1000 })" class="font-semibold text-indigo-600 hover:underline">
              + Add Row
            </button>
          </div>
          <div class="space-y-2 max-h-56 overflow-y-auto">
            <div v-for="(c, idx) in structForm.components" :key="idx" class="flex items-center gap-2">
              <select v-model="c.fees_category" class="flex-1 rounded-lg border border-slate-200 px-2.5 py-1.5">
                <option v-for="cat in setup.fee_categories || []" :key="cat.name" :value="cat.name">{{ cat.category_name }}</option>
              </select>
              <input v-model.number="c.amount" type="number" min="1" class="w-28 rounded-lg border border-slate-200 px-2.5 py-1.5" />
              <button v-if="structForm.components.length > 1" type="button" @click="structForm.components.splice(idx, 1)" class="text-rose-600 font-semibold px-2">✕</button>
            </div>
          </div>
        </div>
        <div class="mt-5 flex justify-end gap-2">
          <button type="button" @click="showStructureModal = false" class="rounded-lg border border-slate-200 px-4 py-2 text-xs font-semibold text-slate-700">Cancel</button>
          <button type="button" @click="submitStructure" class="rounded-lg bg-[#0f172a] px-4 py-2 text-xs font-semibold text-white">Save &amp; Submit</button>
        </div>
      </div>
    </div>

    <!-- Printable Receipt Modal -->
    <FeeReceiptModal :receipt="activeReceipt" @close="activeReceipt = null" />
  </div>
</template>

<script setup>
import { computed, onMounted, reactive, ref } from 'vue'
import { portalCall } from '@/lib/api'
import FeeReceiptModal from '@/components/FeeReceiptModal.vue'
import OdooControlPanel from '@/components/odoo/OdooControlPanel.vue'

const tabs = [
  { id: 'students', label: 'Paid / Not Paid Students' },
  { id: 'invoices', label: 'Invoices & Collections' },
  { id: 'structures', label: 'Fee Structures & Categories' },
  { id: 'schedule', label: 'Generate Section Fees' },
]

const activeTab = ref('students')
const studentStatusFilter = ref('All')
const overview = ref({})
const setup = ref({})
const error = ref('')
const toast = ref('')

const filters = reactive({ status: 'All', program: 'All', student_group: 'All', search: '' })
const paymentInv = ref(null)
const payForm = reactive({ payment_method: 'Cash', reference_no: '' })
const recordingPay = ref(false)
const activeReceipt = ref(null)

const newCategoryName = ref('')
const showStructureModal = ref(false)
const structForm = reactive({ program: '', academic_year: '', components: [] })

const schedForm = reactive({ fee_structure: '', student_group: '', due_date: '' })
const generating = ref(false)

function formatCurrency(val) {
  return Number(val || 0).toLocaleString('en-IN')
}

function statusClass(st) {
  if (st === 'Paid') return 'bg-emerald-50 text-emerald-700'
  if (st === 'Overdue') return 'bg-rose-50 text-rose-700'
  return 'bg-amber-50 text-amber-700'
}

function studentFeeClass(st) {
  if (st === 'Paid') return 'odoo-pill-success'
  if (st === 'Overdue') return 'odoo-pill-danger'
  if (st === 'Not Paid') return 'odoo-pill-warning'
  return 'bg-gray-100 text-gray-600'
}

const filteredStudents = computed(() => {
  const list = overview.value.students || []
  if (studentStatusFilter.value === 'All') return list
  if (studentStatusFilter.value === 'Paid') return list.filter((s) => s.is_paid)
  if (studentStatusFilter.value === 'Overdue') return list.filter((s) => s.fee_status === 'Overdue')
  if (studentStatusFilter.value === 'Not Paid') return list.filter((s) => !s.is_paid && s.fee_status !== 'No Invoice')
  return list
})

async function loadOverview() {
  overview.value = await portalCall('get_finance_overview', { ...filters })
}

async function loadSetup() {
  setup.value = await portalCall('get_fee_setup')
  if (!schedForm.fee_structure && setup.value.fee_structures?.length) {
    schedForm.fee_structure = setup.value.fee_structures[0].name
  }
  if (!schedForm.student_group && setup.value.sections?.length) {
    schedForm.student_group = setup.value.sections[0].name
  }
  if (!schedForm.due_date) {
    schedForm.due_date = new Date(Date.now() + 14 * 86400000).toISOString().slice(0, 10)
  }
}

function openRecordPayment(inv) {
  paymentInv.value = inv
  payForm.payment_method = 'Cash'
  payForm.reference_no = ''
}

async function submitRecordPayment() {
  recordingPay.value = true
  error.value = ''
  try {
    const res = await portalCall('record_admin_payment', {
      invoice_name: paymentInv.value.name,
      payment_method: payForm.payment_method,
      reference_no: payForm.reference_no,
    })
    paymentInv.value = null
    toast.value = `Recorded Payment Entry ${res.payment_entry} for ${res.invoice_name}.`
    await loadOverview()
  } catch (err) {
    error.value = err.message || 'Failed to record payment'
  } finally {
    recordingPay.value = false
  }
}

async function openReceipt(invoiceName) {
  error.value = ''
  try {
    activeReceipt.value = await portalCall('get_fee_receipt', { invoice_name: invoiceName })
  } catch (err) {
    error.value = err.message || 'Failed to load receipt'
  }
}

async function addCategory() {
  if (!newCategoryName.value.trim()) return
  error.value = ''
  try {
    await portalCall('save_fee_category', { category_name: newCategoryName.value.trim() })
    newCategoryName.value = ''
    await loadSetup()
  } catch (err) {
    error.value = err.message || 'Failed to add category'
  }
}

function openStructureModal() {
  structForm.program = setup.value.programs?.[0]?.name || ''
  structForm.academic_year = setup.value.current_academic_year || setup.value.academic_years?.[0]?.name || ''
  structForm.components = [{ fees_category: setup.value.fee_categories?.[0]?.name || '', amount: 5000 }]
  showStructureModal.value = true
}

async function submitStructure() {
  error.value = ''
  try {
    const res = await portalCall('save_fee_structure', {
      program: structForm.program,
      academic_year: structForm.academic_year,
      academic_term: setup.value.current_academic_term,
      components: structForm.components,
    })
    showStructureModal.value = false
    toast.value = `Created & submitted Fee Structure ${res.name}.`
    await loadSetup()
  } catch (err) {
    error.value = err.message || 'Failed to save fee structure'
  }
}

async function generateSectionFees() {
  generating.value = true
  error.value = ''
  try {
    const res = await portalCall('create_fee_schedule_and_generate', { ...schedForm })
    toast.value = `Fee Schedule ${res.fee_schedule} submitted; generated ${res.generated_count} Sales Invoice(s).`
    await Promise.all([loadSetup(), loadOverview()])
  } catch (err) {
    error.value = err.message || 'Failed to generate section fees'
  } finally {
    generating.value = false
  }
}

onMounted(async () => {
  try {
    await Promise.all([loadOverview(), loadSetup()])
  } catch (err) {
    error.value = err.message || 'Failed to load finance console'
  }
})
</script>
