<template>
  <div class="space-y-4">
    <!-- Odoo Control Panel -->
    <OdooControlPanel
      title="Academic Master Console"
      breadcrumb="Academics"
      :searchable="activeTab === 'students'"
      v-model:search="studentFilter.search"
      search-placeholder="Search student name, ID, email..."
      :active-filters="studentActiveChips"
      :record-count="activeTab === 'students' ? `${stuData.total} students` : null"
      @update:search="debouncedLoadStudents"
      @remove-filter="removeStudentFilter"
    >
      <template #primary-action>
        <button v-if="activeTab === 'programs'" type="button" @click="openCourseModal(null)" class="odoo-btn-primary">
          <Plus class="h-3.5 w-3.5" />
          New Course
        </button>
        <button v-else-if="activeTab === 'sections'" type="button" @click="openSectionModal(null)" class="odoo-btn-primary">
          <Plus class="h-3.5 w-3.5" />
          New Section
        </button>
        <button v-else-if="activeTab === 'students'" type="button" @click="openCreateStudentModal" class="odoo-btn-primary">
          <Plus class="h-3.5 w-3.5" />
          Create Student
        </button>
        <button v-else-if="activeTab === 'faculty'" type="button" @click="openInstructorModal(null)" class="odoo-btn-primary">
          <Plus class="h-3.5 w-3.5" />
          New Instructor
        </button>
        <button v-else-if="activeTab === 'rooms'" type="button" @click="openRoomModal(null)" class="odoo-btn-primary">
          <Plus class="h-3.5 w-3.5" />
          New Room
        </button>
      </template>

      <template v-if="activeTab === 'students'" #filters>
        <select v-model="studentFilter.program" @change="loadStudents" class="odoo-input !w-auto !py-1 !text-xs">
          <option value="All">All Programs</option>
          <option v-for="p in stuData.programs" :key="p" :value="p">{{ p }}</option>
        </select>
        <select v-model="studentFilter.section" @change="loadStudents" class="odoo-input !w-auto !py-1 !text-xs">
          <option value="All">All Sections</option>
          <option v-for="s in stuData.sections" :key="s" :value="s">{{ s }}</option>
        </select>
      </template>

      <template #actions>
        <button
          v-if="activeTab === 'programs'"
          type="button"
          @click="openProgramModal(null)"
          class="odoo-btn-secondary"
        >
          <Plus class="h-3.5 w-3.5" />
          New Program
        </button>
        <button v-else-if="activeTab === 'students'" type="button" @click="exportStudents" class="odoo-btn-secondary !py-1.5">
          Export CSV
        </button>
      </template>

      <template #bottom>
        <div class="flex flex-wrap items-center gap-1">
          <button
            v-for="tab in tabs"
            :key="tab.id"
            type="button"
            @click="switchTab(tab.id)"
            class="inline-flex items-center gap-1.5 rounded-md px-3 py-1.5 text-xs font-medium transition border"
            :class="
              activeTab === tab.id
                ? 'bg-brand text-white border-brand'
                : 'bg-panel text-gray-600 border-line hover:bg-gray-100'
            "
          >
            <component :is="tab.icon" class="h-3.5 w-3.5" />
            <span>{{ tab.label }}</span>
          </button>
        </div>
      </template>
    </OdooControlPanel>

    <!-- TAB 1: PROGRAMS & COURSES -->
    <div v-if="activeTab === 'programs'" class="space-y-6">
      <div class="flex flex-wrap items-center justify-between gap-3">
        <h3 class="text-sm font-semibold text-slate-800">Programs & Mapped Courses</h3>
      </div>

      <div class="grid grid-cols-1 lg:grid-cols-2 gap-5">
        <div
          v-for="prog in progData.programs"
          :key="prog.name"
          class="bg-white rounded-2xl border border-slate-200 p-5 space-y-4 shadow-xs"
        >
          <div class="flex items-start justify-between gap-2">
            <div>
              <div class="flex items-center gap-2">
                <span class="rounded-lg bg-indigo-50 px-2.5 py-1 text-xs font-bold text-indigo-700">{{ prog.name }}</span>
                <span class="text-sm font-bold text-slate-900">{{ prog.program_name }}</span>
              </div>
              <div class="text-xs text-slate-500 mt-1">{{ prog.department || 'General' }} · {{ prog.courses.length }} courses</div>
            </div>
            <div class="flex items-center gap-3 shrink-0 text-xs">
              <button
                type="button"
                @click="openProgramModal(prog)"
                class="font-semibold text-slate-600 hover:text-slate-900"
              >
                Edit
              </button>
              <a
                :href="`/desk/program/${encodeURIComponent(prog.name)}`"
                target="_blank"
                class="font-semibold text-indigo-600 hover:text-indigo-800"
              >
                Open in Desk ↗
              </a>
            </div>
          </div>

          <div class="divide-y divide-slate-100 border-t border-slate-100">
            <div
              v-for="c in prog.courses"
              :key="c.course"
              class="py-2.5 flex items-center justify-between gap-2 text-xs"
            >
              <div class="min-w-0 flex items-center gap-2">
                <span class="font-medium text-slate-900 truncate">{{ c.course_name }}</span>
                <button
                  type="button"
                  @click="toggleRequired(prog.name, c)"
                  class="rounded-md px-2 py-0.5 text-3xs font-semibold transition"
                  :class="c.required ? 'bg-emerald-50 text-emerald-700 border border-emerald-200' : 'bg-slate-100 text-slate-500'"
                  title="Click to toggle Required"
                >
                  {{ c.required ? 'Required' : 'Elective' }}
                </button>
              </div>
              <div class="flex items-center gap-2 shrink-0">
                <button
                  type="button"
                  @click="openCourseModal(findCourse(c.course))"
                  class="text-slate-500 hover:text-slate-900 font-medium"
                >
                  Topics / Edit
                </button>
                <button
                  type="button"
                  @click="detachCourse(prog.name, c.course)"
                  class="text-red-500 hover:text-red-700 font-medium"
                >
                  Detach
                </button>
              </div>
            </div>
          </div>

          <!-- Attach Existing Course -->
          <div class="pt-2 border-t border-slate-100 flex items-center gap-2">
            <select
              :value="attachSelection[prog.name] || ''"
              @change="attachSelection[prog.name] = $event.target.value"
              class="odoo-input flex-1 min-w-0"
            >
              <option value="">Attach existing course...</option>
              <option
                v-for="c in unattachedCourses(prog)"
                :key="c.name"
                :value="c.name"
              >
                {{ c.course_name }}
              </option>
            </select>
            <button
              type="button"
              :disabled="!attachSelection[prog.name]"
              @click="attachCourse(prog.name)"
              class="rounded-xl border border-slate-200 bg-white px-3 py-1.5 text-xs font-semibold text-slate-700 hover:bg-slate-50 disabled:opacity-40"
            >
              Attach
            </button>
          </div>
        </div>
      </div>

      <!-- All Courses & Topics Directory -->
      <div class="space-y-3 pt-2">
        <h3 class="text-sm font-semibold text-slate-800">All Courses & Topics ({{ progData.courses.length }})</h3>
        <div class="grid grid-cols-1 md:grid-cols-2 lg:grid-cols-3 gap-4">
          <div
            v-for="c in progData.courses"
            :key="c.name"
            class="bg-white rounded-2xl border border-slate-200 p-4 space-y-2.5 shadow-xs"
          >
            <div class="flex items-start justify-between gap-2">
              <div class="min-w-0">
                <div class="text-xs font-bold text-slate-900 truncate">{{ c.course_name }}</div>
                <div class="text-2xs text-slate-500">{{ c.department || 'General' }}</div>
              </div>
              <div class="flex items-center gap-2 shrink-0 text-2xs">
                <button type="button" @click="openCourseModal(c)" class="font-semibold text-slate-600 hover:text-slate-900">Edit</button>
                <a :href="`/desk/course/${encodeURIComponent(c.name)}`" target="_blank" class="font-semibold text-indigo-600 hover:text-indigo-800">Desk ↗</a>
              </div>
            </div>
            <div class="flex flex-wrap gap-1 pt-1">
              <span
                v-for="t in c.topics || []"
                :key="t.topic"
                class="rounded-md bg-slate-100 px-2 py-0.5 text-3xs font-medium text-slate-700"
              >
                {{ t.topic_name }}
              </span>
              <span v-if="!(c.topics && c.topics.length)" class="text-2xs text-slate-400">No topics linked</span>
            </div>
          </div>
        </div>
      </div>
    </div>

    <!-- TAB 2: SECTIONS (STUDENT GROUP) -->
    <div v-if="activeTab === 'sections'" class="space-y-5">
      <div class="flex items-center justify-between">
        <h3 class="text-sm font-semibold text-slate-800">Sections (Student Groups)</h3>
        <button
          type="button"
          @click="openSectionModal(null)"
          class="inline-flex items-center gap-1.5 rounded-xl bg-brand px-3.5 py-2 text-xs font-semibold text-white hover:bg-brand-hover transition"
        >
          <Plus class="h-3.5 w-3.5" />
          New Section
        </button>
      </div>

      <div class="grid grid-cols-1 md:grid-cols-2 gap-5">
        <div
          v-for="sec in secData.sections"
          :key="sec.name"
          class="bg-white rounded-2xl border border-slate-200 p-5 space-y-4 shadow-xs"
        >
          <div class="flex items-start justify-between">
            <div>
              <div class="flex items-center gap-2">
                <h4 class="text-base font-bold text-slate-900">{{ sec.student_group_name }}</h4>
                <span class="rounded-md bg-indigo-50 px-2 py-0.5 text-2xs font-semibold text-indigo-700">
                  {{ sec.program }}
                </span>
                <span v-if="sec.batch" class="rounded-md bg-slate-100 px-2 py-0.5 text-2xs font-medium text-slate-600">
                  Batch {{ sec.batch }}
                </span>
              </div>
              <div class="text-xs text-slate-500 mt-1">{{ sec.academic_year }} · {{ sec.academic_term || '—' }} · {{ sec.group_based_on || 'Batch' }}</div>
            </div>
            <div class="text-right">
              <div class="text-lg font-bold text-slate-900">{{ sec.student_count }}<span class="text-xs font-normal text-slate-400">/{{ sec.max_strength }}</span></div>
              <div class="text-2xs text-slate-400">Students</div>
            </div>
          </div>

          <div class="flex flex-wrap gap-1.5">
            <span
              v-for="inst in sec.instructors"
              :key="inst.instructor"
              class="inline-flex items-center rounded-lg bg-slate-100 px-2.5 py-1 text-2xs font-medium text-slate-700"
            >
              {{ inst.instructor_name }}
            </span>
            <span v-if="!sec.instructors.length" class="text-xs text-slate-400">No instructors assigned</span>
          </div>

          <div class="pt-2 border-t border-slate-100 flex items-center justify-between gap-2">
            <div class="flex items-center gap-3 text-xs">
              <button
                type="button"
                @click="openSectionModal(sec)"
                class="font-semibold text-slate-600 hover:text-slate-900"
              >
                Edit Section
              </button>
              <a
                :href="`/desk/student-group/${encodeURIComponent(sec.name)}`"
                target="_blank"
                class="font-semibold text-indigo-600 hover:text-indigo-800"
              >
                Open in Desk ↗
              </a>
            </div>
            <button
              type="button"
              @click="openRosterDrawer(sec)"
              class="rounded-xl border border-slate-200 bg-white px-3.5 py-1.5 text-xs font-semibold text-slate-800 hover:bg-slate-50 transition"
            >
              Roster & Instructors
            </button>
          </div>
        </div>
      </div>
    </div>

    <!-- TAB 3: STUDENTS DIRECTORY -->
    <div v-if="activeTab === 'students'" class="space-y-4">
      <div class="odoo-card overflow-hidden">
        <div class="overflow-x-auto">
          <table class="odoo-table">
            <thead>
              <tr>
                <th>Student</th>
                <th>Email</th>
                <th>Program</th>
                <th>Section</th>
                <th class="text-right">Details</th>
              </tr>
            </thead>
            <tbody>
              <tr
                v-for="st in stuData.students"
                :key="st.name"
                @click="openStudentDetail(st.name)"
                class="cursor-pointer"
              >
                <td>
<div class="flex items-center gap-3">
                  <PersonAvatar :name="st.student_name" />
                  <div class="min-w-0"><div class="font-semibold text-gray-900">{{ st.student_name }}</div>
                  <div class="text-2xs font-mono text-gray-400">{{ st.name }}</div>
                  </div>
                  </div>
                </td>
                <td class="text-xs text-gray-600">{{ st.student_email_id || '—' }}</td>
                <td>
                  <span
                    v-if="st.program"
                    class="odoo-pill"
                    :class="st.program === 'BCA' ? 'odoo-pill-info' : 'odoo-pill-plum'"
                  >
                    {{ st.program }}
                  </span>
                  <span v-else class="text-xs text-gray-400">—</span>
                </td>
                <td class="text-xs font-medium text-gray-700">{{ st.section || 'Unassigned' }}</td>
                <td class="text-right">
                  <span class="text-xs font-semibold text-brand hover:underline">Open Sheet →</span>
                </td>
              </tr>
            </tbody>
          </table>
        </div>
      </div>
    </div>

    <!-- TAB 4: FACULTY (INSTRUCTORS) -->
    <div v-if="activeTab === 'faculty'" class="space-y-4">
      <div class="flex items-center justify-between">
        <h3 class="text-sm font-semibold text-slate-800">Faculty Directory ({{ instData.instructors.length }})</h3>
        <button
          type="button"
          @click="openInstructorModal(null)"
          class="inline-flex items-center gap-1.5 rounded-xl bg-brand px-3.5 py-2 text-xs font-semibold text-white hover:bg-brand-hover transition"
        >
          <Plus class="h-3.5 w-3.5" />
          New Instructor
        </button>
      </div>

      <div class="grid grid-cols-1 md:grid-cols-2 lg:grid-cols-3 gap-4">
        <div
          v-for="inst in instData.instructors"
          :key="inst.name"
          class="bg-white rounded-2xl border border-slate-200 p-5 space-y-3 shadow-xs"
        >
          <div class="flex items-start justify-between gap-2">
            <div>
              <h4 class="text-sm font-bold text-slate-900">
                {{ inst.instructor_name }}
                <span v-if="inst.status === 'Left'" class="odoo-pill odoo-pill-neutral ml-1">Left</span>
              </h4>
              <div class="text-xs text-slate-500">{{ inst.email || 'No portal email' }}</div>
              <div class="text-2xs text-indigo-600 font-medium mt-0.5">{{ inst.department || 'Faculty' }}</div>
            </div>
            <div class="flex items-center gap-2 text-xs shrink-0">
              <button
                type="button"
                @click="openInstructorModal(inst)"
                class="font-semibold text-slate-600 hover:text-slate-900"
              >
                Edit / Log
              </button>
              <a
                :href="`/desk/instructor/${encodeURIComponent(inst.name)}`"
                target="_blank"
                class="font-semibold text-indigo-600 hover:text-indigo-800"
              >
                Desk ↗
              </a>
            </div>
          </div>

          <div class="flex items-center justify-between text-xs bg-slate-50 rounded-xl px-3 py-2 border border-slate-100">
            <span class="text-slate-500">Weekly Hours · Log Rows</span>
            <span class="font-bold text-slate-900">{{ inst.weekly_hours }} hrs · {{ (inst.instructor_log || []).length }} logs</span>
          </div>

          <div>
            <div class="text-2xs font-semibold text-slate-400 mb-1.5">Subjects</div>
            <div class="flex flex-wrap gap-1">
              <span
                v-for="c in inst.courses"
                :key="c"
                class="rounded-md bg-slate-100 px-2 py-0.5 text-2xs font-medium text-slate-700"
              >
                {{ c.split(' ')[0] }}
              </span>
              <span v-if="!inst.courses.length" class="text-xs text-slate-400">None assigned</span>
            </div>
          </div>
        </div>
      </div>
    </div>

    <!-- TAB 5: ROOMS -->
    <div v-if="activeTab === 'rooms'" class="space-y-4">
      <div class="flex items-center justify-between">
        <h3 class="text-sm font-semibold text-slate-800">Campus Rooms & Labs ({{ roomData.rooms.length }})</h3>
        <button
          type="button"
          @click="openRoomModal(null)"
          class="inline-flex items-center gap-1.5 rounded-xl bg-brand px-3.5 py-2 text-xs font-semibold text-white hover:bg-brand-hover transition"
        >
          <Plus class="h-3.5 w-3.5" />
          New Room
        </button>
      </div>

      <div class="grid grid-cols-1 sm:grid-cols-2 lg:grid-cols-3 gap-4">
        <div
          v-for="r in roomData.rooms"
          :key="r.name"
          class="bg-white rounded-2xl border border-slate-200 p-5 space-y-3 shadow-xs"
        >
          <div class="flex items-start justify-between">
            <div>
              <div class="flex items-center gap-2">
                <h4 class="text-base font-bold text-slate-900">{{ r.room_name }}</h4>
                <span
                  class="rounded-md px-2 py-0.5 text-3xs font-bold uppercase tracking-wider"
                  :class="r.is_lab ? 'bg-teal-50 text-teal-700 border border-teal-200' : 'bg-slate-100 text-slate-700'"
                >
                  {{ r.is_lab ? 'LAB' : 'Classroom' }}
                </span>
              </div>
              <div class="text-xs font-mono text-slate-400 mt-0.5">{{ r.name }}</div>
            </div>
            <div class="flex items-center gap-2 text-xs">
              <button
                type="button"
                @click="openRoomModal(r)"
                class="font-semibold text-slate-500 hover:text-slate-900"
              >
                Edit
              </button>
              <a
                :href="`/desk/classroom/${encodeURIComponent(r.name)}`"
                target="_blank"
                class="font-semibold text-indigo-600 hover:text-indigo-800"
              >
                Desk ↗
              </a>
            </div>
          </div>
          <div class="flex items-center justify-between text-xs pt-2 border-t border-slate-100">
            <span class="text-slate-500">Room Number: <strong class="text-slate-800">{{ r.room_number || r.room_name }}</strong></span>
            <span class="text-slate-500">Capacity: <strong class="text-slate-800">{{ r.seating_capacity || 30 }}</strong></span>
          </div>
        </div>
      </div>
    </div>

    <!-- MODAL: Program Create/Edit (with Program Course child table) -->
    <div v-if="programModal.open" class="fixed inset-0 z-50 flex items-center justify-center bg-slate-900/50 modal-scrim p-4">
      <div class="w-full max-w-lg bg-white rounded-2xl border border-slate-200 shadow-2xl p-6 space-y-4 max-h-[90vh] overflow-y-auto">
        <div class="flex items-center justify-between">
          <h3 class="text-base font-bold text-slate-900">{{ programModal.original_name ? 'Edit Program' : 'New Program' }}</h3>
          <button type="button" @click="programModal.open = false" class="text-slate-400 hover:text-slate-600"><X class="h-5 w-5" /></button>
        </div>
        <form class="space-y-4" @submit.prevent="saveProgram">
          <div class="grid grid-cols-2 gap-3">
            <div>
              <label class="block text-xs font-semibold text-slate-700 mb-1">Program Name *</label>
              <input v-model="programModal.program_name" required type="text" placeholder="e.g., MCA" class="w-full rounded-xl border border-slate-200 px-3 py-2 text-sm" />
            </div>
            <div>
              <label class="block text-xs font-semibold text-slate-700 mb-1">Abbreviation</label>
              <input v-model="programModal.program_abbreviation" type="text" placeholder="e.g., MCA" class="w-full rounded-xl border border-slate-200 px-3 py-2 text-sm" />
            </div>
          </div>
          <div>
            <label class="block text-xs font-semibold text-slate-700 mb-1">Department</label>
            <select v-model="programModal.department" class="w-full rounded-xl border border-slate-200 pl-3 pr-8 py-2 text-sm bg-white">
              <option value="">Select department</option>
              <option v-for="d in progData.departments" :key="d" :value="d">{{ d }}</option>
            </select>
          </div>

          <div class="space-y-2 border-t border-slate-100 pt-3">
            <div class="flex items-center justify-between">
              <label class="text-xs font-semibold text-slate-700">Program Courses (Child Table)</label>
              <div class="flex gap-2">
                <select v-model="programModal.addCourseId" class="rounded-lg border border-slate-200 pl-3 pr-8 py-1 text-xs bg-white">
                  <option value="">Select course...</option>
                  <option v-for="c in progData.courses" :key="c.name" :value="c.name">{{ c.course_name }}</option>
                </select>
                <button type="button" @click="addCourseToProgramModal" class="rounded-lg bg-slate-100 px-2.5 py-1 text-xs font-semibold text-slate-700">Add</button>
              </div>
            </div>
            <div class="divide-y divide-slate-100 max-h-40 overflow-y-auto border rounded-xl border-slate-200 px-3">
              <div v-for="(pc, idx) in programModal.courses" :key="pc.course" class="py-2 flex items-center justify-between text-xs">
                <span class="font-medium text-slate-800">{{ pc.course }}</span>
                <div class="flex items-center gap-3">
                  <label class="flex items-center gap-1 cursor-pointer">
                    <input v-model="pc.required" type="checkbox" :true-value="1" :false-value="0" />
                    <span>Required</span>
                  </label>
                  <button type="button" @click="programModal.courses.splice(idx, 1)" class="text-red-500 font-semibold">Remove</button>
                </div>
              </div>
              <div v-if="!programModal.courses.length" class="py-3 text-center text-xs text-slate-400">No courses added yet.</div>
            </div>
          </div>

          <div class="flex justify-end gap-2 pt-2">
            <button type="button" @click="programModal.open = false" class="rounded-xl border border-slate-200 px-4 py-2 text-xs font-semibold">Cancel</button>
            <button type="submit" class="rounded-xl bg-brand px-4 py-2 text-xs font-semibold text-white">Save Program</button>
          </div>
        </form>
      </div>
    </div>

    <!-- MODAL: Course Create/Edit (with Course Topic child table) -->
    <div v-if="courseModal.open" class="fixed inset-0 z-50 flex items-center justify-center bg-slate-900/50 modal-scrim p-4">
      <div class="w-full max-w-lg bg-white rounded-2xl border border-slate-200 shadow-2xl p-6 space-y-4 max-h-[90vh] overflow-y-auto">
        <div class="flex items-center justify-between">
          <h3 class="text-base font-bold text-slate-900">{{ courseModal.original_name ? 'Edit Course & Topics' : 'New Course' }}</h3>
          <button type="button" @click="courseModal.open = false" class="text-slate-400 hover:text-slate-600"><X class="h-5 w-5" /></button>
        </div>
        <form class="space-y-4" @submit.prevent="saveCourse">
          <div>
            <label class="block text-xs font-semibold text-slate-700 mb-1">Course Name *</label>
            <input v-model="courseModal.course_name" required type="text" placeholder="e.g., BCA-106 Cloud Computing" class="w-full rounded-xl border border-slate-200 px-3 py-2 text-sm" />
          </div>
          <div>
            <label class="block text-xs font-semibold text-slate-700 mb-1">Department</label>
            <select v-model="courseModal.department" class="w-full rounded-xl border border-slate-200 pl-3 pr-8 py-2 text-sm bg-white">
              <option value="">Select department</option>
              <option v-for="d in progData.departments" :key="d" :value="d">{{ d }}</option>
            </select>
          </div>
          <div v-if="!courseModal.original_name">
            <label class="block text-xs font-semibold text-slate-700 mb-1">Attach to Program (Optional)</label>
            <select v-model="courseModal.program" class="w-full rounded-xl border border-slate-200 pl-3 pr-8 py-2 text-sm bg-white">
              <option value="">None</option>
              <option v-for="p in progData.programs" :key="p.name" :value="p.name">{{ p.name }}</option>
            </select>
          </div>

          <div class="space-y-2 border-t border-slate-100 pt-3">
            <label class="block text-xs font-semibold text-slate-700">Course Topics (Course Topic Child Table)</label>
            <div class="flex gap-2">
              <input
                v-model="courseModal.newTopicName"
                type="text"
                placeholder="Topic name (creates native Topic if new)"
                class="flex-1 rounded-xl border border-slate-200 px-3 py-1.5 text-xs"
              />
              <button type="button" @click="addTopicToCourseModal" class="rounded-xl bg-slate-100 px-3 py-1.5 text-xs font-semibold text-slate-800">
                Add Topic
              </button>
            </div>
            <div class="flex flex-wrap gap-1.5 pt-1">
              <span
                v-for="(t, idx) in courseModal.topics"
                :key="t.topic_name"
                class="inline-flex items-center gap-1.5 rounded-lg bg-slate-100 px-2.5 py-1 text-xs font-medium text-slate-800"
              >
                {{ t.topic_name }}
                <button type="button" @click="courseModal.topics.splice(idx, 1)" class="text-slate-400 hover:text-red-600">×</button>
              </span>
              <span v-if="!courseModal.topics.length" class="text-xs text-slate-400">No topics attached yet.</span>
            </div>
          </div>

          <div class="flex justify-end gap-2 pt-2">
            <button type="button" @click="courseModal.open = false" class="rounded-xl border border-slate-200 px-4 py-2 text-xs font-semibold">Cancel</button>
            <button type="submit" class="rounded-xl bg-brand px-4 py-2 text-xs font-semibold text-white">Save Course</button>
          </div>
        </form>
      </div>
    </div>

    <!-- MODAL: Section Create/Edit -->
    <div v-if="sectionModal.open" class="fixed inset-0 z-50 flex items-center justify-center bg-slate-900/50 modal-scrim p-4">
      <div class="w-full max-w-md bg-white rounded-2xl border border-slate-200 shadow-2xl p-6 space-y-4">
        <div class="flex items-center justify-between">
          <h3 class="text-base font-bold text-slate-900">{{ sectionModal.original_name ? 'Edit Section' : 'Create New Section' }}</h3>
          <button type="button" @click="sectionModal.open = false" class="text-slate-400 hover:text-slate-600"><X class="h-5 w-5" /></button>
        </div>
        <form class="space-y-4" @submit.prevent="saveSection">
          <div>
            <label class="block text-xs font-semibold text-slate-700 mb-1">Section Name *</label>
            <input v-model="sectionModal.student_group_name" required type="text" placeholder="e.g., BCA-2026-C" class="w-full rounded-xl border border-slate-200 px-3 py-2 text-sm" />
          </div>
          <div class="grid grid-cols-2 gap-3">
            <div>
              <label class="block text-xs font-semibold text-slate-700 mb-1">Program *</label>
              <select v-model="sectionModal.program" required class="w-full rounded-xl border border-slate-200 pl-3 pr-8 py-2 text-sm bg-white">
                <option v-for="p in secData.programs" :key="p" :value="p">{{ p }}</option>
              </select>
            </div>
            <div>
              <label class="block text-xs font-semibold text-slate-700 mb-1">Max Strength</label>
              <input v-model.number="sectionModal.max_strength" type="number" min="1" class="w-full rounded-xl border border-slate-200 px-3 py-2 text-sm" />
            </div>
          </div>
          <div class="grid grid-cols-2 gap-3">
            <div>
              <label class="block text-xs font-semibold text-slate-700 mb-1">Academic Year</label>
              <select v-model="sectionModal.academic_year" class="w-full rounded-xl border border-slate-200 pl-3 pr-8 py-2 text-sm bg-white">
                <option v-for="ay in secData.academic_years" :key="ay" :value="ay">{{ ay }}</option>
              </select>
            </div>
            <div>
              <label class="block text-xs font-semibold text-slate-700 mb-1">Academic Term</label>
              <select v-model="sectionModal.academic_term" class="w-full rounded-xl border border-slate-200 pl-3 pr-8 py-2 text-sm bg-white">
                <option value="">None</option>
                <option v-for="at in secData.academic_terms" :key="at.name" :value="at.name">{{ at.term_name }} ({{ at.academic_year }})</option>
              </select>
            </div>
          </div>
          <div class="grid grid-cols-2 gap-3">
            <div>
              <label class="block text-xs font-semibold text-slate-700 mb-1">Batch</label>
              <select v-model="sectionModal.batch" class="w-full rounded-xl border border-slate-200 pl-3 pr-8 py-2 text-sm bg-white">
                <option value="">None</option>
                <option v-for="b in secData.batches" :key="b" :value="b">{{ b }}</option>
              </select>
            </div>
            <div>
              <label class="block text-xs font-semibold text-slate-700 mb-1">Group Based On</label>
              <select v-model="sectionModal.group_based_on" class="w-full rounded-xl border border-slate-200 pl-3 pr-8 py-2 text-sm bg-white">
                <option value="Batch">Batch</option>
                <option value="Course">Course</option>
                <option value="Activity">Activity</option>
              </select>
            </div>
          </div>
          <div class="flex justify-end gap-2 pt-2">
            <button type="button" @click="sectionModal.open = false" class="rounded-xl border border-slate-200 px-4 py-2 text-xs font-semibold">Cancel</button>
            <button type="submit" class="rounded-xl bg-brand px-4 py-2 text-xs font-semibold text-white">Save Section</button>
          </div>
        </form>
      </div>
    </div>

    <!-- DRAWER: Section Roster & Instructors -->
    <div v-if="rosterDrawer.open" class="fixed inset-0 z-50 flex justify-end bg-slate-900/40 modal-scrim">
      <div class="w-full max-w-lg bg-white h-full shadow-2xl p-6 flex flex-col overflow-y-auto space-y-5">
        <div class="flex items-center justify-between pb-4 border-b border-slate-200">
          <div>
            <h3 class="text-base font-bold text-slate-900">{{ rosterDrawer.section?.student_group_name }}</h3>
            <p class="text-xs text-slate-500">
              {{ rosterDrawer.section?.program }} · {{ rosterDrawer.section?.student_count }} students ·
              <a :href="`/desk/student-group/${encodeURIComponent(rosterDrawer.section?.name || '')}`" target="_blank" class="text-indigo-600 font-semibold">Open in Desk ↗</a>
            </p>
          </div>
          <button type="button" @click="rosterDrawer.open = false" class="text-slate-400 hover:text-slate-600"><X class="h-5 w-5" /></button>
        </div>

        <!-- Instructors Child Table -->
        <div class="space-y-2 border-b border-slate-200 pb-4">
          <h4 class="text-xs font-bold text-slate-500">Assigned Instructors (Student Group Instructor)</h4>
          <div class="flex gap-2">
            <select v-model="rosterDrawer.addInstructorId" class="flex-1 rounded-xl border border-slate-200 pl-3 pr-8 py-2 text-xs bg-white">
              <option value="">Assign instructor...</option>
              <option v-for="inst in availableInstructorsInRoster" :key="inst.name" :value="inst.name">
                {{ inst.instructor_name }} ({{ inst.name }})
              </option>
            </select>
            <button
              type="button"
              :disabled="!rosterDrawer.addInstructorId"
              @click="addInstructorToRoster"
              class="rounded-xl bg-brand px-3.5 py-2 text-xs font-semibold text-white disabled:opacity-40"
            >
              Assign
            </button>
          </div>
          <div class="flex flex-wrap gap-1.5 pt-1">
            <span
              v-for="inst in rosterDrawer.section?.instructors || []"
              :key="inst.instructor"
              class="inline-flex items-center gap-1.5 rounded-lg bg-indigo-50 px-2.5 py-1 text-xs font-medium text-indigo-800"
            >
              {{ inst.instructor_name }}
              <button type="button" @click="removeInstructorFromRoster(inst.instructor)" class="text-indigo-400 hover:text-red-600 font-bold">×</button>
            </span>
            <span v-if="!(rosterDrawer.section?.instructors?.length)" class="text-xs text-slate-400">No instructors assigned.</span>
          </div>
        </div>

        <!-- Students Child Table -->
        <div class="flex-1 flex flex-col min-h-0 space-y-2">
          <h4 class="text-xs font-bold text-slate-500">Student Roster (Student Group Student)</h4>
          <div class="flex gap-2">
            <select v-model="rosterDrawer.addStudentId" class="flex-1 rounded-xl border border-slate-200 pl-3 pr-8 py-2 text-xs bg-white">
              <option value="">Add student to section...</option>
              <option v-for="st in availableToAddInRoster" :key="st.name" :value="st.name">
                {{ st.student_name }} ({{ st.name }})
              </option>
            </select>
            <button
              type="button"
              :disabled="!rosterDrawer.addStudentId"
              @click="addStudentToRoster"
              class="rounded-xl bg-brand px-3.5 py-2 text-xs font-semibold text-white disabled:opacity-40"
            >
              Add
            </button>
          </div>

          <div class="flex-1 overflow-y-auto divide-y divide-slate-100 mt-1">
            <div
              v-for="s in rosterDrawer.section?.roster || []"
              :key="s.student"
              class="py-2.5 flex items-center justify-between text-xs"
            >
              <div>
                <div class="font-semibold text-slate-900">#{{ s.group_roll_number }} · {{ s.student_name }}</div>
                <div class="text-slate-400">{{ s.email }}</div>
              </div>
              <button
                type="button"
                @click="removeStudentFromRoster(s.student)"
                class="text-red-500 hover:text-red-700 font-semibold"
              >
                Remove
              </button>
            </div>
          </div>
        </div>
      </div>
    </div>

    <!-- DRAWER: Student Detail (Odoo Form Sheet) -->
    <div v-if="studentDrawer.open" class="fixed inset-0 z-50 flex justify-end bg-gray-900/40 modal-scrim">
      <div class="w-full max-w-xl bg-canvas h-full shadow-2xl flex flex-col overflow-hidden">
        <!-- Sheet Top Action Bar -->
        <div class="bg-white border-b border-line px-5 py-3 flex flex-wrap items-center justify-between gap-2 shrink-0">
          <div class="flex items-center gap-2">
            <button
              v-if="studentDrawer.data?.student"
              type="button"
              @click="openEditStudentModal(studentDrawer.data)"
              class="odoo-btn-primary !py-1 !px-3 !text-xs"
            >
              Edit
            </button>
            <button
              v-if="studentDrawer.data?.student"
              type="button"
              @click="openAdminIdCard(studentDrawer.data.student.name)"
              class="odoo-btn-secondary !py-1 !px-3 !text-xs"
            >
              ID Card
            </button>
            <a
              v-if="studentDrawer.data?.student"
              :href="`/desk/student/${encodeURIComponent(studentDrawer.data.student.name)}`"
              target="_blank"
              class="odoo-btn-secondary !py-1 !px-2.5 !text-xs"
            >
              Desk ↗
            </a>
          </div>
          <div class="flex items-center gap-2">
            <OdooStatusBar :stages="['Enrolled', 'Active']" current="Active" />
            <button type="button" @click="studentDrawer.open = false" class="text-gray-400 hover:text-gray-600 p-1">
              <X class="h-4 w-4" />
            </button>
          </div>
        </div>

        <div class="flex-1 overflow-y-auto p-5">
          <SkeletonRows v-if="studentDrawer.loading" />
          <div v-else-if="studentDrawer.data" class="odoo-card overflow-hidden">
            <!-- Smart Stat Buttons Row -->
            <div class="border-b border-line-soft bg-panel px-5 py-3 flex flex-wrap items-center justify-between gap-3">
              <div>
                <h3 class="text-base font-bold text-gray-900">{{ studentDrawer.data.student.student_name }}</h3>
                <p class="text-2xs font-mono text-gray-500">{{ studentDrawer.data.student.name }}</p>
              </div>
              <div class="flex flex-wrap gap-2">
                <OdooStatButton
                  :icon="UserCheck"
                  :value="`${studentDrawer.data.attendance.percentage}%`"
                  label="Attendance"
                  tone="teal"
                  :clickable="false"
                />
                <OdooStatButton
                  :icon="Banknote"
                  :value="studentDrawer.data.fees.status"
                  :label="`₹${studentDrawer.data.fees.pending_amount.toLocaleString('en-IN')} due`"
                  :tone="studentDrawer.data.fees.pending_amount > 0 ? 'amber' : 'emerald'"
                  :clickable="false"
                />
                <OdooStatButton
                  :icon="BookOpen"
                  :value="(studentDrawer.data.enrollment?.courses || []).length"
                  label="Courses"
                  tone="plum"
                  :clickable="false"
                />
              </div>
            </div>

            <!-- 2-Column Metadata Grid -->
            <div class="p-5 grid grid-cols-1 sm:grid-cols-2 gap-4 text-xs border-b border-line-soft">
              <div>
                <div class="text-2xs font-semibold text-gray-400">Email</div>
                <div class="font-medium text-gray-900 mt-0.5">{{ studentDrawer.data.student.student_email_id || '—' }}</div>
              </div>
              <div>
                <div class="text-2xs font-semibold text-gray-400">Mobile</div>
                <div class="font-medium text-gray-900 mt-0.5">{{ studentDrawer.data.student.student_mobile_number || '—' }}</div>
              </div>
              <div>
                <div class="text-2xs font-semibold text-gray-400">Program</div>
                <div class="font-semibold text-brand mt-0.5">{{ studentDrawer.data.enrollment?.program || '—' }}</div>
              </div>
              <div>
                <div class="text-2xs font-semibold text-gray-400">Section</div>
                <div class="font-semibold text-gray-900 mt-0.5">{{ studentDrawer.data.section || '—' }}</div>
              </div>
            </div>

            <!-- Notebook Section: Enrolled Courses -->
            <div v-if="studentDrawer.data.enrollment?.courses?.length" class="p-5">
              <div class="text-2xs font-bold uppercase tracking-wider text-brand mb-2.5">
                Enrolled Courses ({{ studentDrawer.data.enrollment.name }})
              </div>
              <div class="grid grid-cols-1 gap-1.5">
                <div
                  v-for="c in studentDrawer.data.enrollment.courses"
                  :key="c"
                  class="rounded-md bg-panel border border-line-soft px-3 py-2 text-xs font-medium text-gray-800"
                >
                  {{ c }}
                </div>
              </div>
            </div>
          </div>
        </div>
      </div>
    </div>

    <!-- MODAL: Direct Create Student -->
    <div v-if="createStudentModal.open" class="fixed inset-0 z-50 flex items-center justify-center bg-slate-900/50 modal-scrim p-4">
      <div class="w-full max-w-lg bg-white rounded-2xl border border-slate-200 shadow-2xl p-6 space-y-4 max-h-[90vh] overflow-y-auto">
        <div class="flex items-center justify-between">
          <div>
            <h3 class="text-base font-bold text-slate-900">Create Student (Direct Enrollment)</h3>
            <p class="text-2xs text-slate-500">Creates User, Student, submitted Program Enrollment + Courses, and Section Roster row.</p>
          </div>
          <button type="button" @click="createStudentModal.open = false" class="text-slate-400 hover:text-slate-600"><X class="h-5 w-5" /></button>
        </div>
        <form class="space-y-3" @submit.prevent="submitCreateStudent">
          <div class="grid grid-cols-2 gap-3">
            <div>
              <label class="block text-xs font-semibold text-slate-700 mb-1">First Name *</label>
              <input v-model="createStudentModal.first_name" required type="text" class="w-full rounded-xl border border-slate-200 px-3 py-2 text-sm" />
            </div>
            <div>
              <label class="block text-xs font-semibold text-slate-700 mb-1">Last Name</label>
              <input v-model="createStudentModal.last_name" type="text" class="w-full rounded-xl border border-slate-200 px-3 py-2 text-sm" />
            </div>
          </div>
          <div class="grid grid-cols-2 gap-3">
            <div>
              <label class="block text-xs font-semibold text-slate-700 mb-1">Email *</label>
              <input v-model="createStudentModal.student_email_id" required type="email" placeholder="student@demo.edu" class="w-full rounded-xl border border-slate-200 px-3 py-2 text-sm" />
            </div>
            <div>
              <label class="block text-xs font-semibold text-slate-700 mb-1">Mobile</label>
              <input v-model="createStudentModal.student_mobile_number" type="text" class="w-full rounded-xl border border-slate-200 px-3 py-2 text-sm" />
            </div>
          </div>
          <div class="grid grid-cols-2 gap-3">
            <div>
              <label class="block text-xs font-semibold text-slate-700 mb-1">Gender</label>
              <select v-model="createStudentModal.gender" class="w-full rounded-xl border border-slate-200 pl-3 pr-8 py-2 text-sm bg-white">
                <option value="">Select</option>
                <option v-for="g in stuData.genders" :key="g" :value="g">{{ g }}</option>
              </select>
            </div>
            <div>
              <label class="block text-xs font-semibold text-slate-700 mb-1">Date of Birth</label>
              <input v-model="createStudentModal.date_of_birth" type="date" class="w-full rounded-xl border border-slate-200 px-3 py-2 text-sm" />
            </div>
          </div>
          <div class="grid grid-cols-2 gap-3">
            <div>
              <label class="block text-xs font-semibold text-slate-700 mb-1">Program *</label>
              <select v-model="createStudentModal.program" required @change="onCreateStudentProgramChange" class="w-full rounded-xl border border-slate-200 pl-3 pr-8 py-2 text-sm bg-white">
                <option v-for="p in stuData.programs" :key="p" :value="p">{{ p }}</option>
              </select>
            </div>
            <div>
              <label class="block text-xs font-semibold text-slate-700 mb-1">Target Section *</label>
              <select v-model="createStudentModal.student_group" required class="w-full rounded-xl border border-slate-200 pl-3 pr-8 py-2 text-sm bg-white">
                <option v-for="s in filteredSectionsForCreateStudent" :key="s.name" :value="s.name">{{ s.student_group_name }}</option>
              </select>
            </div>
          </div>
          <div class="grid grid-cols-2 gap-3">
            <div>
              <label class="block text-xs font-semibold text-slate-700 mb-1">Academic Year</label>
              <select v-model="createStudentModal.academic_year" class="w-full rounded-xl border border-slate-200 pl-3 pr-8 py-2 text-sm bg-white">
                <option v-for="ay in stuData.academic_years" :key="ay" :value="ay">{{ ay }}</option>
              </select>
            </div>
            <div>
              <label class="block text-xs font-semibold text-slate-700 mb-1">Academic Term</label>
              <select v-model="createStudentModal.academic_term" class="w-full rounded-xl border border-slate-200 pl-3 pr-8 py-2 text-sm bg-white">
                <option value="">None</option>
                <option v-for="at in stuData.academic_terms" :key="at.name" :value="at.name">{{ at.term_name }} ({{ at.academic_year }})</option>
              </select>
            </div>
          </div>
          <div>
            <label class="block text-xs font-semibold text-slate-700 mb-1">Portal Password</label>
            <input v-model="createStudentModal.password" type="text" class="w-full rounded-xl border border-slate-200 px-3 py-2 text-sm" />
          </div>
          <div class="flex justify-end gap-2 pt-2">
            <button type="button" @click="createStudentModal.open = false" class="rounded-xl border border-slate-200 px-4 py-2 text-xs font-semibold">Cancel</button>
            <button type="submit" :disabled="createStudentModal.saving" class="rounded-xl bg-brand px-4 py-2 text-xs font-semibold text-white disabled:opacity-50">
              {{ createStudentModal.saving ? 'Creating...' : 'Create & Enroll Student' }}
            </button>
          </div>
        </form>
      </div>
    </div>

    <!-- MODAL: Edit Student -->
    <div v-if="editStudentModal.open" class="fixed inset-0 z-50 flex items-center justify-center bg-slate-900/50 modal-scrim p-4">
      <div class="w-full max-w-md bg-white rounded-2xl border border-slate-200 shadow-2xl p-6 space-y-4">
        <div class="flex items-center justify-between">
          <h3 class="text-base font-bold text-slate-900">Edit Student ({{ editStudentModal.student_id }})</h3>
          <button type="button" @click="editStudentModal.open = false" class="text-slate-400 hover:text-slate-600"><X class="h-5 w-5" /></button>
        </div>
        <form class="space-y-3" @submit.prevent="submitEditStudent">
          <div class="grid grid-cols-2 gap-3">
            <div>
              <label class="block text-xs font-semibold text-slate-700 mb-1">First Name *</label>
              <input v-model="editStudentModal.first_name" required type="text" class="w-full rounded-xl border border-slate-200 px-3 py-2 text-sm" />
            </div>
            <div>
              <label class="block text-xs font-semibold text-slate-700 mb-1">Last Name</label>
              <input v-model="editStudentModal.last_name" type="text" class="w-full rounded-xl border border-slate-200 px-3 py-2 text-sm" />
            </div>
          </div>
          <div class="grid grid-cols-2 gap-3">
            <div>
              <label class="block text-xs font-semibold text-slate-700 mb-1">Mobile</label>
              <input v-model="editStudentModal.student_mobile_number" type="text" class="w-full rounded-xl border border-slate-200 px-3 py-2 text-sm" />
            </div>
            <div>
              <label class="block text-xs font-semibold text-slate-700 mb-1">Gender</label>
              <select v-model="editStudentModal.gender" class="w-full rounded-xl border border-slate-200 pl-3 pr-8 py-2 text-sm bg-white">
                <option value="">Select</option>
                <option v-for="g in stuData.genders" :key="g" :value="g">{{ g }}</option>
              </select>
            </div>
          </div>
          <div class="grid grid-cols-2 gap-3">
            <div>
              <label class="block text-xs font-semibold text-slate-700 mb-1">Date of Birth</label>
              <input v-model="editStudentModal.date_of_birth" type="date" class="w-full rounded-xl border border-slate-200 px-3 py-2 text-sm" />
            </div>
            <div>
              <label class="block text-xs font-semibold text-slate-700 mb-1">Section (Transfer)</label>
              <select v-model="editStudentModal.student_group" class="w-full rounded-xl border border-slate-200 pl-3 pr-8 py-2 text-sm bg-white">
                <option value="">Unassigned</option>
                <option v-for="s in stuData.sections_detail" :key="s.name" :value="s.name">{{ s.student_group_name }} ({{ s.program }})</option>
              </select>
            </div>
          </div>
          <label class="flex items-center gap-2 text-xs font-medium text-slate-700 pt-1">
            <input v-model="editStudentModal.enabled" type="checkbox" :true-value="1" :false-value="0" />
            <span>Student Account Enabled</span>
          </label>
          <div class="flex justify-end gap-2 pt-2">
            <button type="button" @click="editStudentModal.open = false" class="rounded-xl border border-slate-200 px-4 py-2 text-xs font-semibold">Cancel</button>
            <button type="submit" class="rounded-xl bg-brand px-4 py-2 text-xs font-semibold text-white">Save Changes</button>
          </div>
        </form>
      </div>
    </div>

    <!-- MODAL: Instructor Create/Edit (with Instructor Log child table) -->
    <div v-if="instModal.open" class="fixed inset-0 z-50 flex items-center justify-center bg-slate-900/50 modal-scrim p-4">
      <div class="w-full max-w-2xl bg-white rounded-2xl border border-slate-200 shadow-2xl p-6 space-y-4 max-h-[90vh] overflow-y-auto">
        <div class="flex items-center justify-between">
          <div>
            <h3 class="text-base font-bold text-slate-900">{{ instModal.instructor_id ? 'Edit Instructor & Log' : 'New Instructor' }}</h3>
            <a
              v-if="instModal.instructor_id"
              :href="`/desk/instructor/${encodeURIComponent(instModal.instructor_id)}`"
              target="_blank"
              class="text-xs font-semibold text-indigo-600 hover:text-indigo-800"
            >
              Open in Desk ↗
            </a>
          </div>
          <button type="button" @click="instModal.open = false" class="text-slate-400 hover:text-slate-600"><X class="h-5 w-5" /></button>
        </div>
        <form class="space-y-4" @submit.prevent="saveInstructor">
          <div class="grid grid-cols-1 sm:grid-cols-2 gap-3">
            <div>
              <label class="block text-xs font-semibold text-slate-700 mb-1">Instructor Name *</label>
              <input v-model="instModal.instructor_name" required type="text" placeholder="e.g., Prof. Neha Kapoor" class="w-full rounded-xl border border-slate-200 px-3 py-2 text-sm" />
            </div>
            <div>
              <label class="block text-xs font-semibold text-slate-700 mb-1">Department</label>
              <select v-model="instModal.department" class="w-full rounded-xl border border-slate-200 pl-3 pr-8 py-2 text-sm bg-white">
                <option value="">Select department</option>
                <option v-for="d in instData.departments" :key="d" :value="d">{{ d }}</option>
              </select>
            </div>
            <div>
              <label class="block text-xs font-semibold text-slate-700 mb-1">Portal Email (Optional)</label>
              <input v-model="instModal.email" type="email" placeholder="teacher@demo.edu" class="w-full rounded-xl border border-slate-200 px-3 py-2 text-sm" />
            </div>
            <div>
              <label class="block text-xs font-semibold text-slate-700 mb-1">Portal Password (Optional)</label>
              <input v-model="instModal.password" type="text" placeholder="Demo@1234" class="w-full rounded-xl border border-slate-200 px-3 py-2 text-sm" />
            </div>
            <div>
              <label class="block text-xs font-semibold text-slate-700 mb-1">Status</label>
              <select v-model="instModal.status" class="w-full rounded-xl border border-slate-200 pl-3 pr-8 py-2 text-sm bg-white">
                <option value="Active">Active</option>
                <option value="Left">Left (portal access off)</option>
              </select>
            </div>
          </div>

          <!-- Native Instructor Log Child Table -->
          <div class="space-y-2 border-t border-slate-200 pt-3">
            <div class="flex items-center justify-between">
              <label class="text-xs font-bold text-slate-600">Instructor Log (Child Table)</label>
              <button type="button" @click="addInstructorLogRow" class="rounded-lg bg-slate-100 px-3 py-1 text-xs font-semibold text-slate-800 hover:bg-slate-200">
                + Add Log Row
              </button>
            </div>
            <div class="space-y-2">
              <div
                v-for="(row, idx) in instModal.instructor_log"
                :key="idx"
                class="rounded-xl border border-slate-200 bg-slate-50/70 p-3 grid grid-cols-2 sm:grid-cols-3 gap-2 text-xs"
              >
                <select v-model="row.academic_year" required class="rounded-lg border border-slate-200 bg-white pl-3 pr-8 py-1.5">
                  <option value="">Academic Year *</option>
                  <option v-for="ay in instData.academic_years" :key="ay" :value="ay">{{ ay }}</option>
                </select>
                <select v-model="row.academic_term" class="rounded-lg border border-slate-200 bg-white pl-3 pr-8 py-1.5">
                  <option value="">Academic Term</option>
                  <option v-for="at in instData.academic_terms" :key="at.name" :value="at.name">{{ at.term_name }}</option>
                </select>
                <select v-model="row.program" required class="rounded-lg border border-slate-200 bg-white pl-3 pr-8 py-1.5">
                  <option value="">Program *</option>
                  <option v-for="p in instData.programs" :key="p" :value="p">{{ p }}</option>
                </select>
                <select v-model="row.course" class="rounded-lg border border-slate-200 bg-white pl-3 pr-8 py-1.5">
                  <option value="">Course</option>
                  <option v-for="c in instData.courses" :key="c" :value="c">{{ c }}</option>
                </select>
                <select v-model="row.student_group" class="rounded-lg border border-slate-200 bg-white pl-3 pr-8 py-1.5">
                  <option value="">Section (Student Group)</option>
                  <option v-for="sg in instData.sections" :key="sg" :value="sg">{{ sg }}</option>
                </select>
                <div class="flex items-center justify-between gap-2">
                  <input v-model="row.other_details" type="text" placeholder="Notes" class="w-full rounded-lg border border-slate-200 bg-white px-2 py-1.5" />
                  <button type="button" @click="instModal.instructor_log.splice(idx, 1)" class="text-red-500 font-bold px-1">×</button>
                </div>
              </div>
              <div v-if="!instModal.instructor_log.length" class="text-xs text-slate-400 text-center py-3 border border-dashed border-slate-200 rounded-xl">
                No Instructor Log entries yet.
              </div>
            </div>
          </div>

          <div class="flex justify-end gap-2 pt-2">
            <button type="button" @click="instModal.open = false" class="rounded-xl border border-slate-200 px-4 py-2 text-xs font-semibold">Cancel</button>
            <button type="submit" class="rounded-xl bg-brand px-4 py-2 text-xs font-semibold text-white">Save Instructor</button>
          </div>
        </form>
      </div>
    </div>

    <!-- MODAL: Room Create/Edit -->
    <div v-if="roomModal.open" class="fixed inset-0 z-50 flex items-center justify-center bg-slate-900/50 modal-scrim p-4">
      <div class="w-full max-w-md bg-white rounded-2xl border border-slate-200 shadow-2xl p-6 space-y-4">
        <div class="flex items-center justify-between">
          <h3 class="text-base font-bold text-slate-900">{{ roomModal.room_id ? 'Edit Room' : 'New Room' }}</h3>
          <button type="button" @click="roomModal.open = false" class="text-slate-400 hover:text-slate-600"><X class="h-5 w-5" /></button>
        </div>
        <form class="space-y-4" @submit.prevent="saveRoom">
          <div>
            <label class="block text-xs font-semibold text-slate-700 mb-1">Room Name *</label>
            <input v-model="roomModal.room_name" required type="text" placeholder="e.g., CS-LAB-2" class="w-full rounded-xl border border-slate-200 px-3 py-2 text-sm" />
          </div>
          <div class="grid grid-cols-2 gap-3">
            <div>
              <label class="block text-xs font-semibold text-slate-700 mb-1">Room Number</label>
              <input v-model="roomModal.room_number" type="text" placeholder="e.g., CS-LAB-2" class="w-full rounded-xl border border-slate-200 px-3 py-2 text-sm" />
            </div>
            <div>
              <label class="block text-xs font-semibold text-slate-700 mb-1">Seating Capacity</label>
              <input v-model.number="roomModal.seating_capacity" type="number" min="1" class="w-full rounded-xl border border-slate-200 px-3 py-2 text-sm" />
            </div>
          </div>
          <div class="flex justify-end gap-2 pt-2">
            <button type="button" @click="roomModal.open = false" class="rounded-xl border border-slate-200 px-4 py-2 text-xs font-semibold">Cancel</button>
            <button type="submit" class="rounded-xl bg-brand px-4 py-2 text-xs font-semibold text-white">Save Room</button>
          </div>
        </form>
      </div>
    </div>

    <StudentIdCardModal :card="adminIdCard" @close="adminIdCard = null" />
  </div>
</template>

<script setup>
import PersonAvatar from '@/components/PersonAvatar.vue'
import SkeletonRows from '@/components/SkeletonRows.vue'
import { computed, onMounted, reactive, ref, watch } from 'vue'
import { useRoute, useRouter } from 'vue-router'
import { BookOpen, Layers, Users, UserCheck, Building2, Plus, X, Banknote } from 'lucide-vue-next'
import { portalCall } from '@/lib/api'
import { localDateStr } from '@/lib/dates'
import { downloadCsv } from '@/lib/csv'
import { useToastStore } from '@/stores/toast'
import StudentIdCardModal from '@/components/StudentIdCardModal.vue'
import OdooControlPanel from '@/components/odoo/OdooControlPanel.vue'
import OdooStatusBar from '@/components/odoo/OdooStatusBar.vue'
import OdooStatButton from '@/components/odoo/OdooStatButton.vue'

const toastStore = useToastStore()
const adminIdCard = ref(null)
async function openAdminIdCard(studentId) {
  try {
    adminIdCard.value = await portalCall('get_student_id_card', { student_id: studentId })
  } catch (err) {
    notify(err.message, 'error')
  }
}

const tabs = [
  { id: 'programs', label: 'Programs & Courses', icon: BookOpen },
  { id: 'sections', label: 'Sections', icon: Layers },
  { id: 'students', label: 'Students', icon: Users },
  { id: 'faculty', label: 'Faculty', icon: UserCheck },
  { id: 'rooms', label: 'Rooms', icon: Building2 },
]
const route = useRoute()
const router = useRouter()
const activeTab = ref('programs')

function notify(msg, type = 'success') {
  if (type === 'error') toastStore.error(msg)
  else toastStore.success(msg)
}

const studentActiveChips = computed(() => {
  const chips = []
  if (studentFilter.program !== 'All') chips.push({ key: 'program', prefix: 'Program', label: studentFilter.program })
  if (studentFilter.section !== 'All') chips.push({ key: 'section', prefix: 'Section', label: studentFilter.section })
  return chips
})

function removeStudentFilter(key) {
  if (key === 'program') studentFilter.program = 'All'
  if (key === 'section') studentFilter.section = 'All'
  loadStudents()
}

// Programs & Courses
const progData = reactive({ programs: [], courses: [], departments: [], all_topics: [] })
const attachSelection = reactive({})
const programModal = reactive({
  open: false,
  original_name: '',
  program_name: '',
  program_abbreviation: '',
  department: '',
  courses: [],
  addCourseId: '',
})
const courseModal = reactive({
  open: false,
  original_name: '',
  course_name: '',
  department: '',
  program: '',
  topics: [],
  newTopicName: '',
})

async function loadPrograms() {
  const res = await portalCall('get_academics_programs_courses')
  progData.programs = res.programs || []
  progData.courses = res.courses || []
  progData.departments = res.departments || []
  progData.all_topics = res.all_topics || []
}

function findCourse(courseName) {
  return progData.courses.find((c) => c.name === courseName) || { name: courseName, course_name: courseName, topics: [] }
}

function unattachedCourses(prog) {
  const attached = new Set(prog.courses.map((c) => c.course))
  return progData.courses.filter((c) => !attached.has(c.name))
}

function openProgramModal(prog) {
  programModal.original_name = prog?.name || ''
  programModal.program_name = prog?.program_name || ''
  programModal.program_abbreviation = prog?.program_abbreviation || ''
  programModal.department = prog?.department || progData.departments[0] || ''
  programModal.courses = (prog?.courses || []).map((c) => ({ course: c.course, required: c.required ? 1 : 0 }))
  programModal.addCourseId = ''
  programModal.open = true
}

function addCourseToProgramModal() {
  if (!programModal.addCourseId) return
  if (!programModal.courses.some((c) => c.course === programModal.addCourseId)) {
    programModal.courses.push({ course: programModal.addCourseId, required: 1 })
  }
  programModal.addCourseId = ''
}

async function saveProgram() {
  try {
    await portalCall('save_program', {
      original_name: programModal.original_name || null,
      program_name: programModal.program_name,
      program_abbreviation: programModal.program_abbreviation,
      department: programModal.department,
      courses: programModal.courses,
    })
    programModal.open = false
    notify('Program saved.')
    await loadPrograms()
  } catch (err) {
    notify(err.message, 'error')
  }
}

async function toggleRequired(progName, c) {
  const nextVal = c.required ? 0 : 1
  try {
    await portalCall('toggle_program_course_required', { program: progName, course: c.course, required: nextVal })
    c.required = nextVal
    notify(`Updated ${c.course_name} (${nextVal ? 'Required' : 'Elective'}).`)
  } catch (err) {
    notify(err.message, 'error')
  }
}

function openCourseModal(course) {
  courseModal.original_name = course?.name || ''
  courseModal.course_name = course?.course_name || ''
  courseModal.department = course?.department || progData.departments[0] || ''
  courseModal.program = ''
  courseModal.topics = (course?.topics || []).map((t) => ({ topic: t.topic, topic_name: t.topic_name }))
  courseModal.newTopicName = ''
  courseModal.open = true
}

function addTopicToCourseModal() {
  const name = courseModal.newTopicName.trim()
  if (!name) return
  if (!courseModal.topics.some((t) => t.topic_name === name)) {
    courseModal.topics.push({ topic: name, topic_name: name })
  }
  courseModal.newTopicName = ''
}

async function saveCourse() {
  try {
    await portalCall('save_course', {
      original_name: courseModal.original_name || null,
      course_name: courseModal.course_name,
      department: courseModal.department,
      program: courseModal.program,
      topics: courseModal.topics,
    })
    courseModal.open = false
    notify('Course & topics saved.')
    await loadPrograms()
  } catch (err) {
    notify(err.message, 'error')
  }
}

async function attachCourse(progName) {
  const course = attachSelection[progName]
  if (!course) return
  try {
    await portalCall('attach_course_to_program', { program: progName, course })
    attachSelection[progName] = ''
    notify(`Attached ${course} to ${progName}.`)
    await loadPrograms()
  } catch (err) {
    notify(err.message, 'error')
  }
}

async function detachCourse(progName, course) {
  try {
    await portalCall('detach_course_from_program', { program: progName, course })
    notify(`Detached ${course} from ${progName}.`)
    await loadPrograms()
  } catch (err) {
    notify(err.message, 'error')
  }
}

// Sections
const secData = reactive({
  sections: [],
  all_students: [],
  programs: [],
  batches: [],
  academic_years: [],
  academic_terms: [],
  instructors: [],
  defaults: { academic_year: '', academic_term: '' },
})
const sectionModal = reactive({
  open: false,
  original_name: '',
  student_group_name: '',
  program: 'BCA',
  academic_year: '',
  academic_term: '',
  batch: '',
  group_based_on: 'Batch',
  max_strength: 30,
})
const rosterDrawer = reactive({ open: false, section: null, addStudentId: '', addInstructorId: '' })

async function loadSections() {
  const res = await portalCall('get_academics_sections')
  secData.sections = res.sections || []
  secData.all_students = res.all_students || []
  secData.programs = res.programs || []
  secData.batches = res.batches || []
  secData.academic_years = res.academic_years || []
  secData.academic_terms = res.academic_terms || []
  secData.instructors = res.instructors || []
  secData.defaults = res.defaults || { academic_year: '', academic_term: '' }
  if (rosterDrawer.open && rosterDrawer.section) {
    rosterDrawer.section = secData.sections.find((s) => s.name === rosterDrawer.section.name) || null
  }
}

function openSectionModal(sec) {
  sectionModal.original_name = sec?.name || ''
  sectionModal.student_group_name = sec?.student_group_name || ''
  sectionModal.program = sec?.program || secData.programs[0] || 'BCA'
  sectionModal.academic_year = sec?.academic_year || secData.defaults.academic_year || ''
  sectionModal.academic_term = sec?.academic_term || secData.defaults.academic_term || ''
  sectionModal.batch = sec?.batch || ''
  sectionModal.group_based_on = sec?.group_based_on || 'Batch'
  sectionModal.max_strength = sec?.max_strength || 30
  sectionModal.open = true
}

async function saveSection() {
  try {
    await portalCall('save_section', { ...sectionModal })
    sectionModal.open = false
    notify('Section saved.')
    await loadSections()
  } catch (err) {
    notify(err.message, 'error')
  }
}

function openRosterDrawer(sec) {
  rosterDrawer.section = sec
  rosterDrawer.addStudentId = ''
  rosterDrawer.addInstructorId = ''
  rosterDrawer.open = true
}

const availableToAddInRoster = computed(() => {
  const current = new Set((rosterDrawer.section?.roster || []).map((r) => r.student))
  return secData.all_students.filter((s) => !current.has(s.name))
})

const availableInstructorsInRoster = computed(() => {
  const current = new Set((rosterDrawer.section?.instructors || []).map((i) => i.instructor))
  return secData.instructors.filter((i) => !current.has(i.name))
})

async function addStudentToRoster() {
  if (!rosterDrawer.addStudentId) return
  try {
    await portalCall('update_section_roster', {
      student_group: rosterDrawer.section.name,
      add_student: rosterDrawer.addStudentId,
    })
    rosterDrawer.addStudentId = ''
    await loadSections()
  } catch (err) {
    notify(err.message, 'error')
  }
}

async function removeStudentFromRoster(studentId) {
  try {
    await portalCall('update_section_roster', {
      student_group: rosterDrawer.section.name,
      remove_student: studentId,
    })
    await loadSections()
  } catch (err) {
    notify(err.message, 'error')
  }
}

async function addInstructorToRoster() {
  if (!rosterDrawer.addInstructorId) return
  try {
    await portalCall('update_section_roster', {
      student_group: rosterDrawer.section.name,
      add_instructor: rosterDrawer.addInstructorId,
    })
    rosterDrawer.addInstructorId = ''
    await loadSections()
  } catch (err) {
    notify(err.message, 'error')
  }
}

async function removeInstructorFromRoster(instructorId) {
  try {
    await portalCall('update_section_roster', {
      student_group: rosterDrawer.section.name,
      remove_instructor: instructorId,
    })
    await loadSections()
  } catch (err) {
    notify(err.message, 'error')
  }
}

// Students
const stuData = reactive({
  students: [],
  total: 0,
  programs: [],
  sections: [],
  sections_detail: [],
  academic_years: [],
  academic_terms: [],
  genders: [],
  defaults: { academic_year: '', academic_term: '' },
})
const studentFilter = reactive({ search: '', program: 'All', section: 'All' })
const studentDrawer = reactive({ open: false, loading: false, data: null })
const createStudentModal = reactive({
  open: false,
  saving: false,
  first_name: '',
  last_name: '',
  student_email_id: '',
  student_mobile_number: '',
  gender: '',
  date_of_birth: '',
  program: '',
  academic_year: '',
  academic_term: '',
  student_group: '',
  password: 'Demo@1234',
})
const editStudentModal = reactive({
  open: false,
  student_id: '',
  first_name: '',
  last_name: '',
  student_mobile_number: '',
  gender: '',
  date_of_birth: '',
  enabled: 1,
  student_group: '',
})

let stuTimer = null
function debouncedLoadStudents() {
  clearTimeout(stuTimer)
  stuTimer = setTimeout(loadStudents, 250)
}

function exportStudents() {
  downloadCsv(
    `students_${localDateStr()}.csv`,
    [
      ['Student ID', 'name'],
      ['Name', 'student_name'],
      ['Email', 'student_email_id'],
      ['Mobile', 'student_mobile_number'],
      ['Gender', 'gender'],
      ['Date of Birth', 'date_of_birth'],
      ['Joining Date', 'joining_date'],
      ['Program', 'program'],
      ['Section', 'section'],
      ['Active', 'active'],
    ],
    stuData.students.map((s) => ({ ...s, active: s.enabled ? 'Yes' : 'No' }))
  )
}

async function loadStudents() {
  const res = await portalCall('get_academics_students', { ...studentFilter })
  stuData.students = res.students || []
  stuData.total = res.total || 0
  stuData.programs = res.programs || []
  stuData.sections = res.sections || []
  stuData.sections_detail = res.sections_detail || []
  stuData.academic_years = res.academic_years || []
  stuData.academic_terms = res.academic_terms || []
  stuData.genders = res.genders || []
  stuData.defaults = res.defaults || { academic_year: '', academic_term: '' }
}

const filteredSectionsForCreateStudent = computed(() => {
  return stuData.sections_detail.filter((s) => !createStudentModal.program || s.program === createStudentModal.program)
})

function onCreateStudentProgramChange() {
  const first = filteredSectionsForCreateStudent.value[0]
  createStudentModal.student_group = first ? first.name : ''
}

function openCreateStudentModal() {
  createStudentModal.first_name = ''
  createStudentModal.last_name = ''
  createStudentModal.student_email_id = ''
  createStudentModal.student_mobile_number = ''
  createStudentModal.gender = stuData.genders[0] || ''
  createStudentModal.date_of_birth = ''
  createStudentModal.program = stuData.programs[0] || ''
  createStudentModal.academic_year = stuData.defaults.academic_year || stuData.academic_years[0] || ''
  createStudentModal.academic_term = stuData.defaults.academic_term || ''
  createStudentModal.password = 'Demo@1234'
  onCreateStudentProgramChange()
  createStudentModal.open = true
}

async function submitCreateStudent() {
  createStudentModal.saving = true
  try {
    const res = await portalCall('create_student_direct', { ...createStudentModal })
    createStudentModal.open = false
    notify(`Created & enrolled ${res.student_name} (${res.student}) into ${res.student_group} with ${res.courses_count} courses.`)
    await loadStudents()
  } catch (err) {
    notify(err.message, 'error')
  } finally {
    createStudentModal.saving = false
  }
}

function openEditStudentModal(detail) {
  const st = detail.student
  editStudentModal.student_id = st.name
  editStudentModal.first_name = st.first_name || ''
  editStudentModal.last_name = st.last_name || ''
  editStudentModal.student_mobile_number = st.student_mobile_number || ''
  editStudentModal.gender = st.gender || ''
  editStudentModal.date_of_birth = st.date_of_birth || ''
  editStudentModal.enabled = st.enabled ? 1 : 0
  editStudentModal.student_group = detail.section || ''
  editStudentModal.open = true
}

async function submitEditStudent() {
  try {
    await portalCall('update_student_direct', { ...editStudentModal })
    editStudentModal.open = false
    notify('Student updated.')
    await loadStudents()
    if (studentDrawer.open && studentDrawer.data?.student?.name === editStudentModal.student_id) {
      await openStudentDetail(editStudentModal.student_id)
    }
  } catch (err) {
    notify(err.message, 'error')
  }
}

async function openStudentDetail(studentId) {
  studentDrawer.open = true
  studentDrawer.loading = true
  studentDrawer.data = null
  try {
    studentDrawer.data = await portalCall('get_student_detail', { student_id: studentId })
  } catch (err) {
    notify(err.message, 'error')
  } finally {
    studentDrawer.loading = false
  }
}

// Faculty
const instData = reactive({
  instructors: [],
  departments: [],
  academic_years: [],
  academic_terms: [],
  programs: [],
  courses: [],
  sections: [],
  defaults: { academic_year: '', academic_term: '' },
})
const instModal = reactive({
  open: false,
  instructor_id: '',
  instructor_name: '',
  department: '',
  email: '',
  password: '',
  status: 'Active',
  instructor_log: [],
})

async function loadInstructors() {
  const res = await portalCall('get_academics_instructors')
  instData.instructors = res.instructors || []
  instData.departments = res.departments || []
  instData.academic_years = res.academic_years || []
  instData.academic_terms = res.academic_terms || []
  instData.programs = res.programs || []
  instData.courses = res.courses || []
  instData.sections = res.sections || []
  instData.defaults = res.defaults || { academic_year: '', academic_term: '' }
}

function openInstructorModal(inst) {
  instModal.instructor_id = inst?.name || ''
  instModal.instructor_name = inst?.instructor_name || ''
  instModal.department = inst?.department || instData.departments[0] || ''
  instModal.email = inst?.email || ''
  instModal.password = ''
  instModal.status = inst?.status || 'Active'
  instModal.instructor_log = (inst?.instructor_log || []).map((r) => ({ ...r }))
  instModal.open = true
}

function addInstructorLogRow() {
  instModal.instructor_log.push({
    academic_year: instData.defaults.academic_year || instData.academic_years[0] || '',
    academic_term: instData.defaults.academic_term || '',
    department: instModal.department || '',
    program: instData.programs[0] || '',
    course: '',
    student_group: '',
    other_details: '',
  })
}

async function saveInstructor() {
  try {
    await portalCall('save_instructor', {
      instructor_id: instModal.instructor_id || null,
      instructor_name: instModal.instructor_name,
      department: instModal.department,
      email: instModal.email,
      password: instModal.password,
      status: instModal.status,
      instructor_log: instModal.instructor_log,
    })
    instModal.open = false
    notify('Instructor & log saved.')
    await loadInstructors()
  } catch (err) {
    notify(err.message, 'error')
  }
}

// Rooms
const roomData = reactive({ rooms: [] })
const roomModal = reactive({ open: false, room_id: '', room_name: '', room_number: '', seating_capacity: 30 })

async function loadRooms() {
  const res = await portalCall('get_academics_rooms')
  roomData.rooms = res.rooms || []
}

function openRoomModal(r) {
  roomModal.room_id = r?.name || ''
  roomModal.room_name = r?.room_name || ''
  roomModal.room_number = r?.room_number || ''
  roomModal.seating_capacity = r?.seating_capacity || 30
  roomModal.open = true
}

async function saveRoom() {
  try {
    await portalCall('save_room', { ...roomModal })
    roomModal.open = false
    notify('Room saved.')
    await loadRooms()
  } catch (err) {
    notify(err.message, 'error')
  }
}

async function switchTab(id) {
  activeTab.value = id
  if (id === 'programs') await loadPrograms()
  else if (id === 'sections') await loadSections()
  else if (id === 'students') await loadStudents()
  else if (id === 'faculty') await loadInstructors()
  else if (id === 'rooms') await loadRooms()
}

// Quick search opens a student with ?student=<id>
async function openLinkedStudent() {
  const id = route.query.student
  if (!id) return
  await switchTab('students')
  openStudentDetail(String(id))
  router.replace({ path: route.path })
}

onMounted(async () => {
  await loadPrograms()
  openLinkedStudent()
})
watch(() => route.query.student, openLinkedStudent)
</script>
