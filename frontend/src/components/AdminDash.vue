<template>
  <main class="admin-page">
    <header class="top-bar">
      <RouterLink to="/" class="site-name">Summit Trails</RouterLink>
      <button type="button" @click="logout">Log out</button>
    </header>

    <section class="page-content">
      <h1>Admin dashboard</h1>
      <p class="intro">Manage routes, staff, accounts, and trekking activity.</p>

      <div class="summary">
        <p>Total treks: <strong>{{ reports.total_treks || 0 }}</strong></p>
        <p>Open treks: <strong>{{ reports.open_treks || 0 }}</strong></p>
        <p>Staff: <strong>{{ reports.staff || 0 }}</strong></p>
        <p>Users: <strong>{{ reports.users || 0 }}</strong></p>
        <p>Total bookings: <strong>{{ reports.total_bookings || 0 }}</strong></p>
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
        <button
          type="button"
          :class="{ selected: activeTab === 'users' }"
          @click="activeTab = 'users'"
        >
          Users
        </button>
        <button
          type="button"
          :class="{ selected: activeTab === 'bookings' }"
          @click="activeTab = 'bookings'"
        >
          Bookings
        </button>
        <button
          type="button"
          :class="{ selected: activeTab === 'reports' }"
          @click="activeTab = 'reports'"
        >
          Reports
        </button>
        <button type="button" :disabled="isLoading" @click="loadData">Refresh</button>
      </nav>

      <form class="search-bar" @submit.prevent="loadData">
        <label for="admin-search">Search users, staff, or treks</label>
        <input id="admin-search" v-model.trim="searchQuery" type="search" />
        <button type="submit" :disabled="isLoading">Search</button>
      </form>

      <p v-if="notice" class="notice" role="status">{{ notice }}</p>
      <p v-if="errorMessage" class="error" role="alert">{{ errorMessage }}</p>
      <p v-if="isLoading">Loading data…</p>

      <template v-else-if="activeTab === 'treks'">
        <section class="panel">
          <h2>{{ editingTrekId ? 'Update trek' : 'Add a trek' }}</h2>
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
            <label>
              Status
              <select v-model="trekForm.status" required>
                <option>Open</option>
                <option>Closed</option>
                <option>Started</option>
                <option>Completed</option>
              </select>
            </label>
            <label class="full-width">
              Description
              <textarea v-model.trim="trekForm.description" rows="3" maxlength="2000"></textarea>
            </label>
            <button class="primary-button full-width" type="submit" :disabled="isSaving">
              {{ isSaving ? 'Saving…' : editingTrekId ? 'Save changes' : 'Add trek' }}
            </button>
            <button
              v-if="editingTrekId"
              type="button"
              :disabled="isSaving"
              @click="cancelTrekEdit"
            >
              Cancel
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
                  <th>Actions</th>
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
                  <td class="action-cell">
                    <button type="button" @click="editTrek(trek)">Edit</button>
                    <button type="button" :disabled="isSaving" @click="deleteTrek(trek)">Remove</button>
                  </td>
                </tr>
              </tbody>
            </table>
          </div>
        </section>
      </template>

      <template v-else-if="activeTab === 'staff'">
        <section class="panel">
          <h2>{{ editingStaffId ? 'Update staff profile' : 'Create a staff account' }}</h2>
          <form v-if="editingStaffId" class="form-grid" @submit.prevent="updateStaff">
            <label>
              Full name
              <input v-model.trim="staffEditForm.name" required maxlength="100" />
            </label>
            <label>
              Phone
              <input v-model.trim="staffEditForm.phone" required maxlength="20" />
            </label>
            <button class="primary-button" type="submit" :disabled="isSaving">
              {{ isSaving ? 'Saving…' : 'Save changes' }}
            </button>
            <button type="button" :disabled="isSaving" @click="cancelStaffEdit">Cancel</button>
          </form>
          <form v-else class="form-grid" @submit.prevent="createStaff">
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
                  <th>Account status</th>
                  <th>Actions</th>
                </tr>
              </thead>
              <tbody>
                <tr v-for="member in staff" :key="member.id">
                  <td>{{ member.name }}</td>
                  <td>{{ member.username || '—' }}</td>
                  <td>{{ member.phone }}</td>
                  <td>{{ member.assigned_trek_name || 'Not assigned' }}</td>
                  <td>{{ accountStatus(member) }}</td>
                  <td><button type="button" @click="editStaff(member)">Edit</button></td>
                </tr>
              </tbody>
            </table>
          </div>
        </section>
      </template>
      <template v-else-if="activeTab === 'users'">
        <section class="panel">
          <h2>All users and staff accounts</h2>
          <p v-if="!users.length">No matching accounts found.</p>
          <div v-else class="table-wrap">
            <table>
              <thead>
                <tr>
                  <th>Username</th>
                  <th>Name</th>
                  <th>Email</th>
                  <th>Role</th>
                  <th>Status</th>
                  <th>Account controls</th>
                </tr>
              </thead>
              <tbody>
                <tr v-for="user in users" :key="user.id">
                  <td>{{ user.username }}</td>
                  <td>{{ user.staff_name || '—' }}</td>
                  <td>{{ user.email }}</td>
                  <td>{{ user.role }}</td>
                  <td>{{ accountStatus(user) }}</td>
                  <td v-if="user.role !== 'admin'" class="action-cell">
                    <button type="button" :disabled="isSaving" @click="updateUserStatus(user, 'active', !user.active)">
                      {{ user.active ? 'Deactivate' : 'Reactivate' }}
                    </button>
                    <button type="button" :disabled="isSaving" @click="updateUserStatus(user, 'blacklisted', !user.blacklisted)">
                      {{ user.blacklisted ? 'Remove blacklist' : 'Blacklist' }}
                    </button>
                  </td>
                  <td v-else>Protected</td>
                </tr>
              </tbody>
            </table>
          </div>
        </section>
      </template>
      <template v-else-if="activeTab === 'bookings'">
        <section class="panel">
          <h2>All bookings</h2>
          <p v-if="!bookings.length">No matching bookings found.</p>
          <div v-else class="table-wrap">
            <table>
              <thead>
                <tr>
                  <th>Trekker</th>
                  <th>Email</th>
                  <th>Trek</th>
                  <th>Location</th>
                  <th>Booked on</th>
                  <th>Booking status</th>
                  <th>Payment status</th>
                </tr>
              </thead>
              <tbody>
                <tr v-for="booking in bookings" :key="booking.id">
                  <td>{{ booking.user.username }}</td>
                  <td>{{ booking.user.email }}</td>
                  <td>{{ booking.trek.name }}</td>
                  <td>{{ booking.trek.location }}</td>
                  <td>{{ formatDateTime(booking.booking_date) }}</td>
                  <td>{{ booking.status }}</td>
                  <td>{{ booking.payment_status || '—' }}</td>
                </tr>
              </tbody>
            </table>
          </div>
        </section>
      </template>
      <template v-else>
        <section class="panel">
          <h2>Trekking statistics</h2>
          <div class="report-grid">
            <p v-for="item in reportItems" :key="item.label">
              {{ item.label }}: <strong>{{ reports[item.key] ?? 0 }}</strong>
            </p>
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
    status: 'Open',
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
      users: [],
      bookings: [],
      reports: {},
      searchQuery: '',
      assignmentSelections: {},
      trekForm: emptyTrekForm(),
      staffForm: emptyStaffForm(),
      editingTrekId: null,
      editingStaffId: null,
      staffEditForm: { name: '', phone: '' },
      isLoading: true,
      isSaving: false,
      busyAssignmentId: null,
      errorMessage: '',
      notice: '',
    }
  },
  computed: {
    reportItems() {
      return [
        { label: 'Trekker accounts', key: 'users' },
        { label: 'Staff accounts', key: 'staff' },
        { label: 'All treks', key: 'total_treks' },
        { label: 'Open treks', key: 'open_treks' },
        { label: 'Completed treks', key: 'completed_treks' },
        { label: 'All bookings', key: 'total_bookings' },
        { label: 'Active bookings', key: 'active_bookings' },
        { label: 'Completed bookings', key: 'completed_bookings' },
        { label: 'Cancelled bookings', key: 'cancelled_bookings' },
      ]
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
        const config = { params: { q: this.searchQuery } }
        const responses = await Promise.allSettled([
          api.get('/api/admin/treks', config),
          api.get('/api/admin/staff', config),
          api.get('/api/admin/users', config),
          api.get('/api/admin/bookings', config),
          api.get('/api/admin/reports'),
        ])
        const [treksResponse, staffResponse, usersResponse, bookingsResponse, reportsResponse] = responses

        if (treksResponse.status === 'fulfilled') {
          this.treks = treksResponse.value.data
          this.assignmentSelections = {}
          this.treks.forEach((trek) => {
            this.assignmentSelections[trek.id] = trek.assigned_staff_id
              ? String(trek.assigned_staff_id)
              : ''
          })
        }
        if (staffResponse.status === 'fulfilled') this.staff = staffResponse.value.data
        if (usersResponse.status === 'fulfilled') this.users = usersResponse.value.data
        if (bookingsResponse.status === 'fulfilled') this.bookings = bookingsResponse.value.data
        if (reportsResponse.status === 'fulfilled') this.reports = reportsResponse.value.data

        const failedResponse = responses.find((response) => response.status === 'rejected')
        if (failedResponse) {
          this.errorMessage =
            failedResponse.reason.response?.data?.error || 'Could not load some dashboard data.'
        }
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
        if (this.editingTrekId) {
          await api.patch(`/api/admin/treks/${this.editingTrekId}`, this.trekForm)
        } else {
          await api.post('/api/admin/treks', this.trekForm)
        }
        const wasEditing = Boolean(this.editingTrekId)
        this.cancelTrekEdit()
        this.notice = wasEditing ? 'Trek updated successfully.' : 'Trek added successfully.'
        await this.loadData()
      } catch (error) {
        this.errorMessage = error.response?.data?.error || 'Could not save the trek.'
      } finally {
        this.isSaving = false
      }
    },
    editTrek(trek) {
      this.editingTrekId = trek.id
      this.trekForm = {
        name: trek.name,
        location: trek.location,
        description: trek.description || '',
        difficulty: trek.difficulty,
        duration: trek.duration,
        available_slots: trek.available_slots,
        start_date: trek.start_date,
        end_date: trek.end_date,
        status: trek.status,
      }
      this.activeTab = 'treks'
      window.scrollTo({ top: 0, behavior: 'smooth' })
    },
    cancelTrekEdit() {
      this.editingTrekId = null
      this.trekForm = emptyTrekForm()
    },
    async deleteTrek(trek) {
      if (!window.confirm(`Remove "${trek.name}"? Routes with booking history cannot be removed.`)) {
        return
      }
      this.isSaving = true
      this.errorMessage = ''
      this.notice = ''
      try {
        await api.delete(`/api/admin/treks/${trek.id}`)
        this.notice = 'Trek removed.'
        if (this.editingTrekId === trek.id) this.cancelTrekEdit()
        await this.loadData()
      } catch (error) {
        this.errorMessage = error.response?.data?.error || 'Could not remove the trek.'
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
    editStaff(member) {
      this.editingStaffId = member.id
      this.staffEditForm = { name: member.name, phone: member.phone }
    },
    cancelStaffEdit() {
      this.editingStaffId = null
      this.staffEditForm = { name: '', phone: '' }
    },
    async updateStaff() {
      this.isSaving = true
      this.errorMessage = ''
      this.notice = ''
      try {
        await api.patch(`/api/admin/staff/${this.editingStaffId}`, this.staffEditForm)
        this.cancelStaffEdit()
        this.notice = 'Staff profile updated.'
        await this.loadData()
      } catch (error) {
        this.errorMessage = error.response?.data?.error || 'Could not update the staff profile.'
      } finally {
        this.isSaving = false
      }
    },
    async updateUserStatus(user, field, value) {
      this.isSaving = true
      this.errorMessage = ''
      this.notice = ''
      try {
        await api.patch(`/api/admin/users/${user.id}/status`, { [field]: value })
        this.notice = 'Account status updated.'
        await this.loadData()
      } catch (error) {
        this.errorMessage = error.response?.data?.error || 'Could not update the account status.'
      } finally {
        this.isSaving = false
      }
    },
    accountStatus(account) {
      if (account.blacklisted) return 'Blacklisted'
      return account.active ? 'Active' : 'Deactivated'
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
    formatDateTime(value) {
      if (!value) return '—'
      return new Intl.DateTimeFormat(undefined, {
        month: 'short',
        day: 'numeric',
        year: 'numeric',
        hour: 'numeric',
        minute: '2-digit',
      }).format(new Date(value))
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

.search-bar {
  display: flex;
  align-items: center;
  flex-wrap: wrap;
  gap: 9px;
  margin: 14px 0;
}

.search-bar label {
  font-size: 13px;
  font-weight: bold;
}

.search-bar input {
  flex: 1 1 220px;
  min-height: 36px;
  padding: 7px 9px;
  border: 1px solid #bbb;
  border-radius: 3px;
  font: inherit;
}

.search-bar button,
.action-cell button {
  padding: 7px 10px;
  border: 1px solid #355b3e;
  border-radius: 4px;
  background: white;
  color: #355b3e;
  cursor: pointer;
}

.action-cell {
  white-space: nowrap;
}

.action-cell button + button {
  margin-left: 5px;
}

.report-grid {
  display: grid;
  grid-template-columns: repeat(auto-fit, minmax(180px, 1fr));
  gap: 10px;
}

.report-grid p {
  margin: 0;
  padding: 14px;
  border: 1px solid #e5e5e5;
  border-radius: 4px;
  background: #fafbf8;
}

.tabs button:disabled,
.primary-button:disabled,
.action-cell button:disabled,
.search-bar button:disabled {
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
