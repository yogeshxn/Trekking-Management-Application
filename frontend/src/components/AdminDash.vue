<template>
  <main class="admin-page">
    <header class="top-bar">
      <RouterLink to="/" class="site-name">Summit Trails</RouterLink>
      <button type="button" @click="logout">Log out</button>
    </header>

    <section class="page-content">
      <h1>Admin dashboard</h1>
      <p class="intro">Add treks, create staff accounts, and assign staff to treks.</p>

      <div class="summary">
        <p>Total treks: <strong>{{ treks.length }}</strong></p>
        <p>Open treks: <strong>{{ openTreksCount }}</strong></p>
        <p>Staff: <strong>{{ staff.length }}</strong></p>
      </div>

      <nav class="tabs" aria-label="Admin sections">
        <button
          type="button"
          :class="{ selected: activeTab === 'treks' }"
          @click="activeTab = 'treks'"
        >
          Treks
        </button>
        <button
          type="button"
          :class="{ selected: activeTab === 'staff' }"
          @click="activeTab = 'staff'"
        >
          Staff
        </button>
        <button type="button" :disabled="isLoading" @click="loadData">Refresh</button>
      </nav>

      <p v-if="notice" class="notice" role="status">{{ notice }}</p>
      <p v-if="errorMessage" class="error" role="alert">{{ errorMessage }}</p>
      <p v-if="isLoading">Loading data…</p>

      <template v-else-if="activeTab === 'treks'">
        <section class="panel">
          <h2>Add a trek</h2>
          <form class="form-grid" @submit.prevent="createTrek">
            <label>
              Trek name
              <input v-model.trim="trekForm.name" required maxlength="100" />
            </label>
            <label>
              Location
              <input v-model.trim="trekForm.location" required maxlength="100" />
            </label>
            <label>
              Difficulty
              <select v-model="trekForm.difficulty" required>
                <option>Easy</option>
                <option>Moderate</option>
                <option>Hard</option>
              </select>
            </label>
            <label>
              Duration (days)
              <input v-model.number="trekForm.duration" type="number" min="1" required />
            </label>
            <label>
              Places available
              <input v-model.number="trekForm.available_slots" type="number" min="1" required />
            </label>
            <label>
              Start date
              <input v-model="trekForm.start_date" type="date" required />
            </label>
            <label>
              End date
              <input v-model="trekForm.end_date" type="date" required />
            </label>
            <label class="full-width">
              Description
              <textarea v-model.trim="trekForm.description" rows="3" maxlength="2000"></textarea>
            </label>
            <button class="primary-button full-width" type="submit" :disabled="isSaving">
              {{ isSaving ? 'Saving…' : 'Add trek' }}
            </button>
          </form>
        </section>

        <section class="panel">
          <h2>All treks</h2>
          <p v-if="!treks.length">No treks have been added yet.</p>
          <div v-else class="table-wrap">
            <table>
              <thead>
                <tr>
                  <th>Name</th>
                  <th>Location</th>
                  <th>Date</th>
                  <th>Places left</th>
                  <th>Status</th>
                  <th>Assigned staff</th>
                </tr>
              </thead>
              <tbody>
                <tr v-for="trek in treks" :key="trek.id">
                  <td>{{ trek.name }}</td>
                  <td>{{ trek.location }}</td>
                  <td>{{ formatDate(trek.start_date) }}</td>
                  <td>{{ trek.available_slots }}</td>
                  <td>{{ trek.status }}</td>
                  <td>
                    <select
                      v-model="assignmentSelections[trek.id]"
                      :aria-label="'Assigned staff for ' + trek.name"
                      :disabled="busyAssignmentId === trek.id"
                      @change="assignStaff(trek)"
                    >
                      <option value="">Not assigned</option>
                      <option v-for="member in staff" :key="member.id" :value="String(member.id)">
                        {{ member.name }}
                      </option>
                    </select>
                  </td>
                </tr>
              </tbody>
            </table>
          </div>
        </section>
      </template>

      <template v-else>
        <section class="panel">
          <h2>Create a staff account</h2>
          <form class="form-grid" @submit.prevent="createStaff">
            <label>
              Full name
              <input v-model.trim="staffForm.name" required maxlength="100" />
            </label>
            <label>
              Phone
              <input v-model.trim="staffForm.phone" required maxlength="20" />
            </label>
            <label>
              Username
              <input v-model.trim="staffForm.username" required maxlength="80" />
            </label>
            <label>
              Email
              <input v-model.trim="staffForm.email" type="email" required maxlength="120" />
            </label>
            <label>
              Password (at least 8 characters)
              <input v-model="staffForm.password" type="password" minlength="8" required />
            </label>
            <label>
              Assign a trek (optional)
              <select v-model="staffForm.assigned_trek_id">
                <option value="">Choose later</option>
                <option v-for="trek in treks" :key="trek.id" :value="String(trek.id)">
                  {{ trek.name }}
                </option>
              </select>
            </label>
            <button class="primary-button full-width" type="submit" :disabled="isSaving">
              {{ isSaving ? 'Saving…' : 'Create staff account' }}
            </button>
          </form>
        </section>

        <section class="panel">
          <h2>Staff list</h2>
          <p v-if="!staff.length">No staff accounts have been added yet.</p>
          <div v-else class="table-wrap">
            <table>
              <thead>
                <tr>
                  <th>Name</th>
                  <th>Username</th>
                  <th>Phone</th>
                  <th>Assigned trek</th>
                </tr>
              </thead>
              <tbody>
                <tr v-for="member in staff" :key="member.id">
                  <td>{{ member.name }}</td>
                  <td>{{ member.username || '—' }}</td>
                  <td>{{ member.phone }}</td>
                  <td>{{ member.assigned_trek_name || 'Not assigned' }}</td>
                </tr>
              </tbody>
            </table>
          </div>
        </section>
      </template>
    </section>
  </main>
</template>

<script>
import { RouterLink } from 'vue-router'
import api from '@/services/api'

function emptyTrekForm() {
  return {
    name: '',
    location: '',
    description: '',
    difficulty: 'Easy',
    duration: 1,
    available_slots: 10,
    start_date: '',
    end_date: '',
  }
}

function emptyStaffForm() {
  return {
    name: '',
    phone: '',
    username: '',
    email: '',
    password: '',
    assigned_trek_id: '',
  }
}

export default {
  name: 'AdminDash',
  components: { RouterLink },
  data() {
    return {
      activeTab: 'treks',
      treks: [],
      staff: [],
      assignmentSelections: {},
      trekForm: emptyTrekForm(),
      staffForm: emptyStaffForm(),
      isLoading: true,
      isSaving: false,
      busyAssignmentId: null,
      errorMessage: '',
      notice: '',
    }
  },
  computed: {
    openTreksCount() {
      return this.treks.filter((trek) => trek.status === 'Open').length
    },
  },
  created() {
    this.loadData()
  },
  methods: {
    async loadData() {
      this.isLoading = true
      this.errorMessage = ''

      try {
        const treksResponse = await api.get('/api/admin/treks')
        const staffResponse = await api.get('/api/admin/staff')
        this.treks = treksResponse.data
        this.staff = staffResponse.data
        this.assignmentSelections = {}

        this.treks.forEach((trek) => {
          this.assignmentSelections[trek.id] = trek.assigned_staff_id
            ? String(trek.assigned_staff_id)
            : ''
        })
      } catch (error) {
        this.errorMessage =
          error.response?.data?.error || 'Could not load the treks and staff list.'
      } finally {
        this.isLoading = false
      }
    },
    async createTrek() {
      this.isSaving = true
      this.errorMessage = ''
      this.notice = ''

      try {
        await api.post('/api/admin/treks', this.trekForm)
        this.trekForm = emptyTrekForm()
        this.notice = 'Trek added successfully.'
        await this.loadData()
      } catch (error) {
        this.errorMessage = error.response?.data?.error || 'Could not add the trek.'
      } finally {
        this.isSaving = false
      }
    },
    async createStaff() {
      this.isSaving = true
      this.errorMessage = ''
      this.notice = ''

      try {
        await api.post('/api/admin/staff', this.staffForm)
        this.staffForm = emptyStaffForm()
        this.notice = 'Staff account created successfully.'
        await this.loadData()
      } catch (error) {
        this.errorMessage = error.response?.data?.error || 'Could not create the staff account.'
      } finally {
        this.isSaving = false
      }
    },
    async assignStaff(trek) {
      this.busyAssignmentId = trek.id
      this.errorMessage = ''
      this.notice = ''

      try {
        const staffId = this.assignmentSelections[trek.id] || null
        await api.patch(`/api/admin/treks/${trek.id}/assignment`, { staff_id: staffId })
        this.notice = 'Staff assignment updated.'
        await this.loadData()
      } catch (error) {
        this.assignmentSelections[trek.id] = trek.assigned_staff_id
          ? String(trek.assigned_staff_id)
          : ''
        this.errorMessage = error.response?.data?.error || 'Could not update the staff assignment.'
      } finally {
        this.busyAssignmentId = null
      }
    },
    formatDate(value) {
      if (!value) return '—'
      const [year, month, day] = value.split('-').map(Number)
      return new Date(year, month - 1, day).toLocaleDateString()
    },
    logout() {
      localStorage.removeItem('token')
      localStorage.removeItem('role')
      this.$router.push('/admin')
    },
  },
}
</script>

<style scoped>
.admin-page {
  min-height: 100vh;
  background: #f4f5f0;
  color: #222;
  font-family: Arial, Helvetica, sans-serif;
}

.top-bar {
  min-height: 60px;
  display: flex;
  align-items: center;
  justify-content: space-between;
  padding: 10px 5%;
  border-bottom: 1px solid #ddd;
  background: white;
}

.site-name {
  color: #294b34;
  font-size: 18px;
  font-weight: bold;
  text-decoration: none;
}

.top-bar button,
.tabs button,
.primary-button {
  padding: 9px 13px;
  border: 1px solid #355b3e;
  border-radius: 4px;
  background: white;
  color: #355b3e;
  cursor: pointer;
}

.page-content {
  max-width: 1000px;
  margin: 0 auto;
  padding: 28px 20px 50px;
}

h1 {
  margin: 0;
  color: #294533;
  font-size: 30px;
}

.intro {
  margin: 8px 0 20px;
  color: #666;
}

.summary {
  display: flex;
  flex-wrap: wrap;
  gap: 12px;
  margin: 18px 0;
}

.summary p {
  margin: 0;
  padding: 12px 16px;
  border: 1px solid #ddd;
  border-radius: 4px;
  background: white;
}

.tabs {
  display: flex;
  flex-wrap: wrap;
  gap: 8px;
  margin: 22px 0 15px;
  padding-bottom: 12px;
  border-bottom: 1px solid #ddd;
}

.tabs button.selected,
.primary-button {
  background: #355b3e;
  color: white;
}

.tabs button:disabled,
.primary-button:disabled {
  cursor: wait;
  opacity: 0.7;
}

.notice,
.error {
  padding: 10px 12px;
  border-radius: 4px;
}

.notice {
  background: #e8f3e5;
  color: #305b35;
}

.error {
  background: #f9e7e4;
  color: #8c3029;
}

.panel {
  margin: 18px 0;
  padding: 18px;
  border: 1px solid #ddd;
  border-radius: 5px;
  background: white;
}

.panel h2 {
  margin: 0 0 15px;
  color: #294533;
  font-size: 20px;
}

.form-grid {
  display: grid;
  grid-template-columns: repeat(2, minmax(0, 1fr));
  gap: 13px;
}

.form-grid label {
  display: grid;
  gap: 6px;
  font-size: 13px;
}

.form-grid input,
.form-grid select,
.form-grid textarea,
table select {
  width: 100%;
  min-height: 36px;
  padding: 7px 9px;
  border: 1px solid #bbb;
  border-radius: 3px;
  background: white;
  color: #222;
  font: inherit;
}

.form-grid textarea {
  resize: vertical;
}

.full-width {
  grid-column: 1 / -1;
}

.primary-button {
  justify-self: start;
}

.table-wrap {
  overflow-x: auto;
}

table {
  width: 100%;
  border-collapse: collapse;
  font-size: 13px;
  text-align: left;
}

th,
td {
  padding: 10px 8px;
  border-bottom: 1px solid #e5e5e5;
}

th {
  color: #405344;
}

table select {
  min-width: 120px;
  font-size: 12px;
}

@media (max-width: 600px) {
  .page-content {
    padding: 22px 14px 35px;
  }

  h1 {
    font-size: 25px;
  }

  .form-grid {
    grid-template-columns: 1fr;
  }

  .full-width {
    grid-column: auto;
  }

  .summary {
    gap: 8px;
  }

  .summary p {
    flex: 1 1 130px;
  }
}
</style>
