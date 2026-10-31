<template>
  <main class="staff-dashboard">
    <header class="staff-header">
      <RouterLink class="staff-brand" to="/">
        <span class="staff-brand-mark" aria-hidden="true">⌃</span>
        <span>summit<span>trails</span></span>
      </RouterLink>
      <div class="staff-header-right">
        <span>FIELD STAFF SPACE</span>
        <button type="button" @click="logout">Log out <span aria-hidden="true">↗</span></button>
      </div>
    </header>

    <section class="staff-main">
      <p class="staff-eyebrow"><span></span> YOUR FIELD DESK</p>
      <div class="staff-welcome">
        <div>
          <h1>{{ dashboard?.staff?.name ? `Welcome, ${dashboard.staff.name}.` : 'Your trail assignment.' }}</h1>
          <p>Everything you need to prepare for the next group, in one place.</p>
        </div>
        <button class="staff-refresh" type="button" :disabled="isLoading" @click="loadDashboard">
          <span aria-hidden="true">↻</span> Refresh details
        </button>
      </div>

      <div v-if="errorMessage" class="staff-error" role="alert">{{ errorMessage }}</div>
      <div v-else-if="isLoading" class="staff-loading" role="status">Loading your field assignment…</div>

      <template v-else-if="dashboard">
        <section v-if="dashboard.trek" class="assigned-trek">
          <div class="assigned-trek-cover">
            <div class="assigned-cover-shade"></div>
            <div class="assigned-cover-content">
              <span class="assigned-label">CURRENT ASSIGNMENT</span>
              <h2>{{ dashboard.trek.name }}</h2>
              <p><span aria-hidden="true">⌖</span> {{ dashboard.trek.location }}</p>
            </div>
            <span class="status-pill" :class="'status-' + dashboard.trek.status.toLowerCase()">{{ dashboard.trek.status }}</span>
          </div>

          <div class="assigned-info">
            <div class="assigned-detail">
              <span class="assigned-detail-label">DATES</span>
              <strong>{{ formatDate(dashboard.trek.start_date) }} – {{ formatDate(dashboard.trek.end_date) }}</strong>
            </div>
            <div class="assigned-detail">
              <span class="assigned-detail-label">DIFFICULTY</span>
              <strong>{{ dashboard.trek.difficulty }}</strong>
            </div>
            <div class="assigned-detail">
              <span class="assigned-detail-label">DURATION</span>
              <strong>{{ dashboard.trek.duration }} {{ dashboard.trek.duration === 1 ? 'day' : 'days' }}</strong>
            </div>
            <div class="assigned-detail">
              <span class="assigned-detail-label">GROUP SIZE</span>
              <strong>{{ dashboard.participants_count }} {{ dashboard.participants_count === 1 ? 'participant' : 'participants' }}</strong>
            </div>
          </div>

          <p v-if="dashboard.trek.description" class="assigned-description">{{ dashboard.trek.description }}</p>

          <div v-if="dashboard.trek.status !== 'Completed'" class="staff-action-bar">
            <div>
              <strong>Manage trek details</strong>
              <p>Set remaining places and control booking availability. Completing the trek marks active bookings complete.</p>
            </div>
            <div class="staff-actions">
              <label>
                <span>Available slots</span>
                <input
                  v-model.number="nextAvailableSlots"
                  type="number"
                  min="0"
                  step="1"
                  required
                  aria-label="Available slots"
                />
              </label>
              <select v-model="nextStatus" aria-label="New trek status">
                <option>Open</option>
                <option>Closed</option>
                <option>Started</option>
              </select>
              <button
                type="button"
                :disabled="isUpdating || (
                  nextStatus === dashboard.trek.status &&
                  nextAvailableSlots === dashboard.trek.available_slots
                )"
                @click="updateTrek"
              >
                {{ isUpdating ? 'Updating…' : 'Save details' }}
              </button>
              <button type="button" :disabled="isUpdating" @click="completeTrek">
                {{ isUpdating ? 'Updating…' : 'Complete trek' }}
              </button>
            </div>
          </div>
          <p v-else class="trek-completed-note">This trek is completed and can no longer be managed.</p>
        </section>

        <section v-else class="no-assignment">
          <span aria-hidden="true">⌁</span>
          <h2>No trek assigned yet</h2>
          <p>Your administrator will assign a trek to your staff account. Refresh this page to check for updates.</p>
        </section>

        <section v-if="dashboard.trek" class="participants-section">
          <div class="participants-heading">
            <div>
              <p class="staff-eyebrow">YOUR GROUP</p>
              <h2>Participants</h2>
            </div>
            <span class="participant-count">{{ dashboard.participants_count }} registered</span>
          </div>

          <div v-if="dashboard.participants.length" class="participant-table-wrap">
            <table class="participant-table">
              <thead>
                <tr>
                  <th>NAME</th>
                  <th>EMAIL</th>
                  <th>BOOKED ON</th>
                </tr>
              </thead>
              <tbody>
                <tr v-for="participant in dashboard.participants" :key="participant.booking_id">
                  <td><span class="participant-avatar">{{ participant.username.slice(0, 1).toUpperCase() }}</span>{{ participant.username }}</td>
                  <td>{{ participant.email }}</td>
                  <td>{{ formatDateTime(participant.booking_date) }}</td>
                </tr>
              </tbody>
            </table>
          </div>
          <div v-else class="participants-empty">No confirmed bookings yet. The roster updates as trekkers reserve their places.</div>
        </section>
      </template>
    </section>
  </main>
</template>

<script>
import { RouterLink } from 'vue-router'
import api from '@/services/api'

export default {
  name: 'StaffDash',
  components: { RouterLink },
  data() {
    return {
      dashboard: null,
      nextStatus: 'Open',
      nextAvailableSlots: 0,
      isLoading: true,
      isUpdating: false,
      errorMessage: '',
    }
  },
  created() {
    this.loadDashboard()
  },
  methods: {
    async loadDashboard() {
      this.isLoading = true
      this.errorMessage = ''
      try {
        const response = await api.get('/api/staff/dashboard')
        this.dashboard = response.data
        if (response.data.trek) {
          this.nextStatus = response.data.trek.status
          this.nextAvailableSlots = response.data.trek.available_slots
        }
      } catch (error) {
        this.errorMessage = error.response?.data?.error || 'Could not load your assignment. Please try again.'
      } finally {
        this.isLoading = false
      }
    },
    async updateTrek(status = this.nextStatus) {
      if (!this.dashboard?.trek) return
      this.isUpdating = true
      this.errorMessage = ''
      try {
        await api.patch(`/api/staff/treks/${this.dashboard.trek.id}/status`, {
          status,
          available_slots: this.nextAvailableSlots,
        })
        await this.loadDashboard()
      } catch (error) {
        this.errorMessage = error.response?.data?.error || 'Could not update the trek details.'
      } finally {
        this.isUpdating = false
      }
    },
    completeTrek() {
      this.updateTrek('Completed')
    },
    formatDate(value) {
      const [year, month, day] = value.split('-').map(Number)
      return new Intl.DateTimeFormat(undefined, { month: 'short', day: 'numeric', year: 'numeric' }).format(
        new Date(year, month - 1, day),
      )
    },
    formatDateTime(value) {
      if (!value) return '—'
      return new Intl.DateTimeFormat(undefined, { month: 'short', day: 'numeric', year: 'numeric' }).format(new Date(value))
    },
    logout() {
      localStorage.removeItem('token')
      localStorage.removeItem('role')
      this.$router.push('/staff')
    },
  },
}
</script>

<style scoped>
.staff-dashboard {
  min-height: 100vh;
  background: #f5f5f0;
  color: #26372c;
  font-family: 'DM Sans', sans-serif;
}

.staff-header {
  height: 76px;
  display: flex;
  align-items: center;
  justify-content: space-between;
  padding: 0 max(6%, calc((100% - 1160px) / 2));
  border-bottom: 1px solid #e4e8df;
  background: #fbfbf8;
}

.staff-brand {
  display: inline-flex;
  align-items: center;
  gap: 9px;
  color: #203b2c;
  font-size: 17px;
  font-weight: 700;
  letter-spacing: -0.7px;
  text-decoration: none;
}

.staff-brand > span:last-child > span {
  color: #7d8a7f;
  font-weight: 500;
}

.staff-brand-mark {
  width: 32px;
  height: 32px;
  display: grid;
  place-items: center;
  border-radius: 50%;
  background: #dce7d8;
  color: #31523d;
  font-size: 23px;
  transform: rotate(180deg);
}

.staff-header-right {
  display: flex;
  align-items: center;
  gap: 22px;
}

.staff-header-right > span,
.staff-eyebrow,
.assigned-label,
.assigned-detail-label {
  color: #778578;
  font-size: 8px;
  font-weight: 600;
  letter-spacing: 1.3px;
}

.staff-header-right button,
.staff-refresh {
  padding: 9px 12px;
  border: 1px solid #dce3d9;
  background: transparent;
  color: #425747;
  cursor: pointer;
  font: inherit;
  font-size: 10px;
  font-weight: 600;
}

.staff-main {
  max-width: 1160px;
  margin: 0 auto;
  padding: 55px 30px 80px;
}

.staff-eyebrow {
  display: flex;
  align-items: center;
  gap: 9px;
  margin: 0 0 12px;
}

.staff-eyebrow > span {
  width: 22px;
  height: 1px;
  background: #718d70;
}

.staff-welcome,
.participants-heading {
  display: flex;
  align-items: flex-end;
  justify-content: space-between;
  gap: 20px;
}

.staff-welcome h1,
.participants-heading h2 {
  margin: 0;
  color: #26372c;
  font-family: 'Playfair Display', Georgia, serif;
  font-size: clamp(31px, 3.8vw, 43px);
  font-weight: 500;
  letter-spacing: -1.2px;
}

.staff-welcome p {
  margin: 9px 0 0;
  color: #788278;
  font-size: 11px;
}

.staff-refresh {
  display: inline-flex;
  align-items: center;
  gap: 8px;
}

.staff-refresh:disabled {
  cursor: wait;
  opacity: 0.6;
}

.staff-error,
.staff-loading {
  margin: 24px 0;
  padding: 13px 15px;
  border: 1px solid #eed9d3;
  background: #fcf3f0;
  color: #994e42;
  font-size: 10px;
}

.staff-loading {
  border-color: #dfe6dc;
  background: #fbfbf8;
  color: #778578;
}

.assigned-trek {
  margin-top: 30px;
  border: 1px solid #e0e6dd;
  background: #fbfbf8;
}

.assigned-trek-cover {
  min-height: 215px;
  position: relative;
  display: flex;
  align-items: flex-end;
  overflow: hidden;
  background: #354a3c url('https://images.unsplash.com/photo-1470770841072-f978cf4d019e?auto=format&fit=crop&w=1600&q=85') center 47% / cover;
}

.assigned-cover-shade {
  position: absolute;
  inset: 0;
  background: linear-gradient(90deg, rgb(14 28 20 / 77%), rgb(14 28 20 / 10%)), linear-gradient(0deg, rgb(14 28 20 / 45%), transparent 65%);
}

.assigned-cover-content {
  position: relative;
  padding: 24px 30px;
  color: white;
}

.assigned-label {
  color: rgb(255 255 255 / 74%);
  font-size: 8px;
}

.assigned-cover-content h2 {
  margin: 8px 0 5px;
  font-family: 'Playfair Display', Georgia, serif;
  font-size: 34px;
  font-weight: 500;
  letter-spacing: -0.8px;
}

.assigned-cover-content p {
  margin: 0;
  color: rgb(255 255 255 / 83%);
  font-size: 10px;
}

.status-pill {
  position: absolute;
  top: 20px;
  right: 20px;
  padding: 6px 10px;
  border-radius: 20px;
  background: #e7efe5;
  color: #476b4d;
  font-size: 8px;
  font-weight: 600;
}

.status-closed {
  background: #f3edda;
  color: #816d36;
}

.status-started {
  background: #e6ecdf;
  color: #496744;
}

.status-completed {
  background: #e4e9e6;
  color: #4e6558;
}

.assigned-info {
  display: grid;
  grid-template-columns: repeat(4, 1fr);
  border-bottom: 1px solid #edf0ea;
}

.assigned-detail {
  display: grid;
  gap: 7px;
  padding: 18px 20px;
  border-right: 1px solid #edf0ea;
}

.assigned-detail:last-child {
  border: 0;
}

.assigned-detail-label {
  color: #8a958a;
  font-size: 7px;
}

.assigned-detail strong {
  color: #425747;
  font-size: 10px;
  font-weight: 600;
}

.assigned-description {
  margin: 0;
  padding: 18px 20px 0;
  color: #7b857c;
  font-size: 10px;
  line-height: 1.7;
}

.staff-action-bar {
  display: flex;
  align-items: center;
  justify-content: space-between;
  gap: 20px;
  padding: 20px;
}

.staff-action-bar strong {
  color: #3a4d3e;
  font-size: 10px;
}

.staff-action-bar p {
  margin: 5px 0 0;
  color: #879087;
  font-size: 8px;
}

.staff-actions {
  display: flex;
  align-items: flex-end;
  flex-wrap: wrap;
  gap: 8px;
}

.staff-actions label {
  display: grid;
  gap: 4px;
  color: #788278;
  font-size: 8px;
}

.staff-actions input {
  width: 95px;
  min-height: 35px;
  padding: 0 8px;
  border: 1px solid #dce3d9;
  background: #fff;
  color: #425747;
  font: inherit;
  font-size: 10px;
}

.staff-actions select,
.staff-actions button {
  min-height: 35px;
  padding: 0 11px;
  border: 1px solid #dce3d9;
  background: #fff;
  color: #425747;
  font: inherit;
  font-size: 9px;
}

.staff-actions button {
  border-color: #31513c;
  background: #31513c;
  color: #fff;
  cursor: pointer;
  font-weight: 600;
}

.staff-actions button:disabled {
  cursor: not-allowed;
  opacity: 0.55;
}

.trek-completed-note {
  margin: 0;
  padding: 16px 20px;
  border-top: 1px solid #edf0ea;
  color: #68786b;
  font-size: 10px;
}

.no-assignment {
  margin-top: 30px;
  padding: 50px 20px;
  border: 1px dashed #d6dfd3;
  background: #fbfbf8;
  text-align: center;
}

.no-assignment > span {
  color: #729170;
  font-size: 28px;
}

.no-assignment h2 {
  margin: 10px 0 6px;
  font-family: 'Playfair Display', Georgia, serif;
  font-size: 22px;
  font-weight: 500;
}

.no-assignment p {
  max-width: 400px;
  margin: 0 auto;
  color: #7b857c;
  font-size: 10px;
  line-height: 1.7;
}

.participants-section {
  margin-top: 44px;
}

.participants-heading {
  align-items: flex-end;
  margin-bottom: 15px;
}

.participants-heading .staff-eyebrow {
  margin-bottom: 6px;
}

.participants-heading h2 {
  font-size: 27px;
}

.participant-count {
  color: #7e897e;
  font-size: 9px;
}

.participant-table-wrap {
  overflow-x: auto;
  border: 1px solid #e0e6dd;
  background: #fbfbf8;
}

.participant-table {
  width: 100%;
  border-collapse: collapse;
  text-align: left;
}

.participant-table th {
  padding: 13px 16px;
  border-bottom: 1px solid #e7ece4;
  color: #869087;
  font-size: 7px;
  font-weight: 600;
  letter-spacing: 1px;
}

.participant-table td {
  padding: 12px 16px;
  border-bottom: 1px solid #edf0ea;
  color: #6d786f;
  font-size: 9px;
}

.participant-table tr:last-child td {
  border: 0;
}

.participant-table td:first-child {
  color: #3b4f40;
  font-weight: 600;
}

.participant-avatar {
  width: 25px;
  height: 25px;
  display: inline-grid;
  margin-right: 9px;
  place-items: center;
  border-radius: 50%;
  background: #e4ebe0;
  color: #476b4d;
  font-size: 9px;
}

.participants-empty {
  padding: 22px;
  border: 1px solid #e0e6dd;
  background: #fbfbf8;
  color: #7b857c;
  font-size: 10px;
  text-align: center;
}

@media (max-width: 700px) {
  .staff-header {
    height: 65px;
    padding: 0 5%;
  }

  .staff-header-right > span {
    display: none;
  }

  .staff-main {
    padding: 37px 5% 55px;
  }

  .staff-welcome {
    align-items: flex-start;
    flex-direction: column;
  }

  .assigned-info {
    grid-template-columns: repeat(2, 1fr);
  }

  .assigned-detail:nth-child(2) {
    border-right: 0;
  }

  .assigned-detail:nth-child(-n + 2) {
    border-bottom: 1px solid #edf0ea;
  }

  .staff-action-bar {
    align-items: flex-start;
    flex-direction: column;
  }

  .staff-actions {
    width: 100%;
  }

  .staff-actions select,
  .staff-actions button {
    flex: 1;
  }
}

@media (max-width: 480px) {
  .staff-welcome h1 {
    font-size: 30px;
  }

  .assigned-trek-cover {
    min-height: 190px;
  }

  .assigned-cover-content {
    padding: 20px;
  }

  .assigned-cover-content h2 {
    font-size: 28px;
  }

  .assigned-info {
    grid-template-columns: 1fr 1fr;
  }

  .assigned-detail {
    padding: 14px;
  }

  .participant-table th,
  .participant-table td {
    padding: 11px 9px;
    font-size: 8px;
  }
}
</style>

<style scoped>
.staff-dashboard,
.staff-header,
.staff-main,
.assigned-trek,
.participants-section {
  color: #222;
  font-family: Arial, Helvetica, sans-serif;
}

.staff-dashboard {
  background: #f4f5f0;
}

.staff-header {
  height: 60px;
  padding: 0 5%;
  border-bottom-color: #d7ddd5;
  background: white;
}

.staff-brand {
  color: #294b34;
  font-family: Arial, Helvetica, sans-serif;
  font-size: 17px;
  letter-spacing: 0;
}

.staff-brand-mark {
  display: none;
}

.staff-header-right > span,
.staff-eyebrow,
.assigned-label,
.assigned-detail-label {
  color: #566a59;
  font-size: 10px;
  letter-spacing: 0.3px;
}

.staff-header-right button,
.staff-refresh {
  border-radius: 4px;
  background: white;
  color: #294b34;
}

.staff-main {
  max-width: 1040px;
  padding-top: 30px;
}

.staff-welcome h1,
.participants-heading h2,
.assigned-cover-content h2,
.no-assignment h2 {
  color: #294533;
  font-family: Arial, Helvetica, sans-serif;
  font-weight: 700;
  letter-spacing: 0;
}

.staff-welcome h1 {
  font-size: clamp(26px, 4vw, 34px);
}

.staff-welcome p,
.assigned-detail strong,
.assigned-action-bar p {
  color: #657066;
  font-size: 11px;
}

.assigned-trek,
.no-assignment,
.participant-table-wrap,
.participants-empty {
  border-color: #d7ddd5;
  border-radius: 4px;
  background: white;
  box-shadow: none;
}

.assigned-trek-cover {
  min-height: 150px;
  background-image: none;
  background-color: #e8eee4;
}

.assigned-cover-shade {
  background: none;
}

.assigned-cover-content {
  color: #294533;
}

.assigned-label {
  color: #566a59;
}

.assigned-cover-content h2 {
  margin: 8px 0 5px;
  font-size: 25px;
}

.assigned-cover-content p {
  color: #526454;
}

.assigned-info {
  grid-template-columns: repeat(4, minmax(0, 1fr));
}

.assigned-detail {
  padding: 14px;
}

.assigned-detail strong {
  color: #35483a;
}

.staff-action-bar strong {
  color: #35483a;
  font-size: 12px;
}

.staff-actions select,
.staff-actions button {
  border-radius: 4px;
  font-size: 11px;
}

.participants-heading h2 {
  font-size: 22px;
}

.participant-table th {
  color: #566a59;
  font-size: 9px;
}

.participant-table td {
  color: #39483d;
  font-size: 11px;
}

.participant-avatar {
  border-radius: 4px;
}

.no-assignment h2 {
  font-size: 20px;
}

.no-assignment p,
.participants-empty {
  color: #687369;
  font-size: 12px;
}

@media (max-width: 700px) {
  .staff-header {
    padding: 0 5%;
  }

  .staff-main {
    padding-top: 24px;
  }

  .assigned-info {
    grid-template-columns: repeat(2, minmax(0, 1fr));
  }
}
</style>
