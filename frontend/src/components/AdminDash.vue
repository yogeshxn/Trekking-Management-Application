<template>
  <main class="admin-dashboard">
    <header class="admin-header">
      <RouterLink class="admin-brand" to="/">
        <span class="admin-brand-mark" aria-hidden="true">⌃</span>
        <span>summit<span>trails</span></span>
      </RouterLink>
      <div class="admin-header-right">
        <span>OPERATIONS DESK</span>
        <button type="button" @click="logout">Log out <span aria-hidden="true">↗</span></button>
      </div>
    </header>

    <section class="admin-main">
      <p class="admin-eyebrow"><span></span> SUMMIT TRAILS ADMINISTRATION</p>
      <div class="admin-welcome">
        <div>
          <h1>Good planning makes <em>great trails.</em></h1>
          <p>Set up upcoming treks and make sure every group has the support it needs.</p>
        </div>
        <button class="admin-refresh" type="button" :disabled="isLoading" @click="loadData">
          <span aria-hidden="true">↻</span> Refresh
        </button>
      </div>

      <div class="admin-stats">
        <div><strong>{{ treks.length }}</strong><span>TOTAL TREKS</span></div>
        <div><strong>{{ openTreksCount }}</strong><span>OPEN FOR BOOKING</span></div>
        <div><strong>{{ staff.length }}</strong><span>STAFF ACCOUNTS</span></div>
      </div>

      <div class="admin-tabs" role="tablist" aria-label="Admin tools">
        <button
          type="button"
          role="tab"
          :aria-selected="activeTab === 'treks'"
          :class="{ 'is-active': activeTab === 'treks' }"
          @click="activeTab = 'treks'"
        >
          Trek management
        </button>
        <button
          type="button"
          role="tab"
          :aria-selected="activeTab === 'staff'"
          :class="{ 'is-active': activeTab === 'staff' }"
          @click="activeTab = 'staff'"
        >
          Staff accounts
        </button>
      </div>

      <p v-if="notice" class="admin-notice" role="status">{{ notice }}</p>
      <p v-if="errorMessage" class="admin-error" role="alert">{{ errorMessage }}</p>
      <div v-if="isLoading" class="admin-state" role="status">Loading operations data…</div>

      <div v-else-if="activeTab === 'treks'" class="admin-content">
        <section class="admin-form-card">
          <div class="admin-section-heading">
            <div>
              <p class="admin-card-eyebrow">PUBLISH A NEW EXPERIENCE</p>
              <h2>Add a trek</h2>
            </div>
            <span class="admin-heading-icon" aria-hidden="true">⌁</span>
          </div>
          <form class="admin-form" @submit.prevent="createTrek">
            <div class="admin-form-grid">
              <label>
                <span>Trek name</span>
                <input v-model.trim="trekForm.name" required maxlength="100" placeholder="e.g. Pine Ridge Traverse" />
              </label>
              <label>
                <span>Location</span>
                <input v-model.trim="trekForm.location" required maxlength="100" placeholder="Region or trailhead" />
              </label>
              <label>
                <span>Difficulty</span>
                <select v-model="trekForm.difficulty" required>
                  <option>Easy</option>
                  <option>Moderate</option>
                  <option>Hard</option>
                </select>
              </label>
              <label>
                <span>Duration (days)</span>
                <input v-model.number="trekForm.duration" type="number" min="1" required />
              </label>
              <label>
                <span>Available places</span>
                <input v-model.number="trekForm.available_slots" type="number" min="1" required />
              </label>
              <label>
                <span>Starts</span>
                <input v-model="trekForm.start_date" type="date" required />
              </label>
              <label>
                <span>Ends</span>
                <input v-model="trekForm.end_date" type="date" required />
              </label>
              <label class="wide-field">
                <span>About this trek</span>
                <textarea v-model.trim="trekForm.description" rows="3" maxlength="2000" placeholder="Share the route highlights and what trekkers can expect."></textarea>
              </label>
            </div>
            <div class="admin-form-footer">
              <p>New treks are published as open and visible to trekkers.</p>
              <button type="submit" :disabled="isSaving">
                {{ isSaving ? 'Publishing…' : 'Publish trek' }} <span aria-hidden="true">↗</span>
              </button>
            </div>
          </form>
        </section>

        <section class="admin-list-section">
          <div class="admin-list-heading">
            <div>
              <p class="admin-card-eyebrow">TRAIL CALENDAR</p>
              <h2>Treks <span>{{ treks.length }}</span></h2>
            </div>
          </div>
          <div v-if="treks.length" class="admin-trek-list">
            <article v-for="trek in treks" :key="trek.id" class="admin-trek-row">
              <div class="admin-trek-symbol" aria-hidden="true">⌁</div>
              <div class="admin-trek-details">
                <h3>{{ trek.name }}</h3>
                <p>{{ trek.location }} <span>·</span> {{ formatDate(trek.start_date) }} <span>·</span> {{ trek.available_slots }} places left</p>
              </div>
              <span class="admin-status" :class="'admin-status--' + trek.status.toLowerCase()">{{ trek.status }}</span>
              <label class="assignment-control">
                <span class="sr-only">Assign staff to {{ trek.name }}</span>
                <select v-model="assignmentSelections[trek.id]" :disabled="busyAssignmentId === trek.id" @change="assignStaff(trek)">
                  <option value="">Unassigned</option>
                  <option v-for="member in staff" :key="member.id" :value="String(member.id)">
                    {{ member.name }}
                  </option>
                </select>
              </label>
            </article>
          </div>
          <div v-else class="admin-empty">No treks have been published yet. Use the form above to add the first one.</div>
        </section>
      </div>

      <div v-else class="admin-content admin-content--staff">
        <section class="admin-form-card">
          <div class="admin-section-heading">
            <div>
              <p class="admin-card-eyebrow">INVITE A FIELD TEAM MEMBER</p>
              <h2>Create staff account</h2>
            </div>
            <span class="admin-heading-icon" aria-hidden="true">◇</span>
          </div>
          <form class="admin-form" @submit.prevent="createStaff">
            <div class="admin-form-grid">
              <label>
                <span>Full name</span>
                <input v-model.trim="staffForm.name" required maxlength="100" autocomplete="name" placeholder="Staff member's name" />
              </label>
              <label>
                <span>Phone</span>
                <input v-model.trim="staffForm.phone" required maxlength="20" autocomplete="tel" placeholder="Contact number" />
              </label>
              <label>
                <span>Username</span>
                <input v-model.trim="staffForm.username" required maxlength="80" autocomplete="username" placeholder="Staff login name" />
              </label>
              <label>
                <span>Email</span>
                <input v-model.trim="staffForm.email" type="email" required maxlength="120" autocomplete="email" placeholder="staff@example.com" />
              </label>
              <label>
                <span>Temporary password</span>
                <input v-model="staffForm.password" type="password" required minlength="8" autocomplete="new-password" placeholder="At least 8 characters" />
              </label>
              <label>
                <span>Assign a trek (optional)</span>
                <select v-model="staffForm.assigned_trek_id">
                  <option value="">Assign later</option>
                  <option v-for="trek in treks" :key="trek.id" :value="String(trek.id)">
                    {{ trek.name }}
                  </option>
                </select>
              </label>
            </div>
            <div class="admin-form-footer">
              <p>Staff sign in through the staff portal using these credentials.</p>
              <button type="submit" :disabled="isSaving">
                {{ isSaving ? 'Creating…' : 'Create staff account' }} <span aria-hidden="true">↗</span>
              </button>
            </div>
          </form>
        </section>

        <section class="admin-list-section">
          <div class="admin-list-heading">
            <div>
              <p class="admin-card-eyebrow">PEOPLE WHO MAKE IT HAPPEN</p>
              <h2>Staff <span>{{ staff.length }}</span></h2>
            </div>
          </div>
          <div v-if="staff.length" class="admin-staff-list">
            <article v-for="member in staff" :key="member.id" class="admin-staff-row">
              <span class="staff-avatar">{{ member.name.slice(0, 1).toUpperCase() }}</span>
              <div class="staff-details">
                <h3>{{ member.name }}</h3>
                <p>@{{ member.username || 'profile only' }} <span>·</span> {{ member.phone }}</p>
              </div>
              <div class="staff-assignment-detail">
                <span>ASSIGNED TREK</span>
                <strong>{{ member.assigned_trek_name || 'Not assigned' }}</strong>
              </div>
            </article>
          </div>
          <div v-else class="admin-empty">No staff accounts have been created. Add a field team member above to enable staff sign-in.</div>
        </section>
      </div>
    </section>
  </main>
</template>

<script>
import { RouterLink } from 'vue-router'
import api from '@/services/api'

function localDate(offset = 0) {
  const date = new Date()
  date.setDate(date.getDate() + offset)
  const localDateValue = new Date(date.getTime() - date.getTimezoneOffset() * 60_000)
  return localDateValue.toISOString().slice(0, 10)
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
      trekForm: {
        name: '',
        location: '',
        description: '',
        difficulty: 'Moderate',
        duration: 1,
        available_slots: 10,
        start_date: localDate(14),
        end_date: localDate(14),
      },
      staffForm: {
        name: '',
        phone: '',
        username: '',
        email: '',
        password: '',
        assigned_trek_id: '',
      },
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
        const [treksResponse, staffResponse] = await Promise.all([
          api.get('/api/admin/treks'),
          api.get('/api/admin/staff'),
        ])
        this.treks = treksResponse.data
        this.staff = staffResponse.data
        this.assignmentSelections = Object.fromEntries(
          this.treks.map((trek) => [trek.id, trek.assigned_staff_id ? String(trek.assigned_staff_id) : '']),
        )
      } catch (error) {
        this.errorMessage = error.response?.data?.error || 'Could not load administration data. Please refresh to try again.'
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
        this.notice = 'The trek is published and ready for bookings.'
        this.trekForm = {
          ...this.trekForm,
          name: '',
          location: '',
          description: '',
          duration: 1,
          available_slots: 10,
          start_date: localDate(14),
          end_date: localDate(14),
        }
        await this.loadData()
      } catch (error) {
        this.errorMessage = error.response?.data?.error || 'Could not publish this trek. Check the details and try again.'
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
        this.notice = 'Staff account created. They can now sign in at the staff portal.'
        this.staffForm = {
          name: '',
          phone: '',
          username: '',
          email: '',
          password: '',
          assigned_trek_id: '',
        }
        await this.loadData()
      } catch (error) {
        this.errorMessage = error.response?.data?.error || 'Could not create the staff account. Check the details and try again.'
      } finally {
        this.isSaving = false
      }
    },
    async assignStaff(trek) {
      this.busyAssignmentId = trek.id
      this.errorMessage = ''
      this.notice = ''
      try {
        await api.patch(`/api/admin/treks/${trek.id}/assignment`, {
          staff_id: this.assignmentSelections[trek.id] || null,
        })
        this.notice = `Staff assignment updated for ${trek.name}.`
        await this.loadData()
      } catch (error) {
        this.assignmentSelections[trek.id] = trek.assigned_staff_id ? String(trek.assigned_staff_id) : ''
        this.errorMessage = error.response?.data?.error || 'Could not update this staff assignment.'
      } finally {
        this.busyAssignmentId = null
      }
    },
    formatDate(value) {
      const [year, month, day] = value.split('-').map(Number)
      return new Intl.DateTimeFormat(undefined, { month: 'short', day: 'numeric', year: 'numeric' }).format(
        new Date(year, month - 1, day),
      )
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
.admin-dashboard {
  min-height: 100vh;
  background: #f5f5f0;
  color: #26372c;
  font-family: 'DM Sans', sans-serif;
}

.admin-header {
  height: 76px;
  display: flex;
  align-items: center;
  justify-content: space-between;
  padding: 0 max(6%, calc((100% - 1160px) / 2));
  border-bottom: 1px solid #e4e8df;
  background: #fbfbf8;
}

.admin-brand {
  display: inline-flex;
  align-items: center;
  gap: 9px;
  color: #203b2c;
  font-size: 17px;
  font-weight: 700;
  letter-spacing: -0.7px;
  text-decoration: none;
}

.admin-brand > span:last-child > span {
  color: #7d8a7f;
  font-weight: 500;
}

.admin-brand-mark {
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

.admin-header-right {
  display: flex;
  align-items: center;
  gap: 22px;
}

.admin-header-right > span,
.admin-eyebrow,
.admin-card-eyebrow,
.admin-stats > div > span {
  color: #778578;
  font-size: 8px;
  font-weight: 600;
  letter-spacing: 1.3px;
}

.admin-header-right button,
.admin-refresh {
  padding: 9px 12px;
  border: 1px solid #dce3d9;
  background: transparent;
  color: #425747;
  cursor: pointer;
  font: inherit;
  font-size: 10px;
  font-weight: 600;
}

.admin-main {
  max-width: 1160px;
  margin: 0 auto;
  padding: 52px 30px 75px;
}

.admin-eyebrow {
  display: flex;
  align-items: center;
  gap: 9px;
  margin: 0 0 12px;
}

.admin-eyebrow > span {
  width: 22px;
  height: 1px;
  background: #718d70;
}

.admin-welcome {
  display: flex;
  align-items: flex-end;
  justify-content: space-between;
  gap: 20px;
}

.admin-welcome h1 {
  margin: 0;
  color: #26372c;
  font-family: 'Playfair Display', Georgia, serif;
  font-size: clamp(31px, 3.7vw, 42px);
  font-weight: 500;
  letter-spacing: -1.2px;
}

.admin-welcome h1 em {
  color: #718c6c;
  font-weight: 500;
}

.admin-welcome p {
  margin: 9px 0 0;
  color: #788278;
  font-size: 10px;
}

.admin-refresh {
  display: inline-flex;
  align-items: center;
  gap: 8px;
}

.admin-refresh:disabled {
  cursor: wait;
  opacity: 0.6;
}

.admin-stats {
  display: grid;
  grid-template-columns: repeat(3, 1fr);
  gap: 11px;
  margin-top: 24px;
}

.admin-stats > div {
  display: grid;
  gap: 5px;
  padding: 13px 16px;
  border: 1px solid #e0e6dd;
  background: #fbfbf8;
}

.admin-stats > div > strong {
  color: #355b3e;
  font-family: 'Playfair Display', Georgia, serif;
  font-size: 24px;
  font-weight: 500;
}

.admin-stats > div > span {
  font-size: 7px;
  letter-spacing: 0.9px;
}

.admin-tabs {
  display: flex;
  gap: 26px;
  margin-top: 28px;
  border-bottom: 1px solid #dfe5dc;
}

.admin-tabs button {
  position: relative;
  padding: 0 0 13px;
  border: 0;
  background: transparent;
  color: #7a847b;
  cursor: pointer;
  font: inherit;
  font-size: 10px;
}

.admin-tabs button.is-active {
  color: #31513c;
  font-weight: 700;
}

.admin-tabs button.is-active::after {
  position: absolute;
  right: 0;
  bottom: -1px;
  left: 0;
  height: 2px;
  background: #597b5b;
  content: '';
}

.admin-notice,
.admin-error {
  margin: 16px 0;
  padding: 11px 14px;
  border: 1px solid #d4e3d0;
  background: #f2f7ef;
  color: #38583c;
  font-size: 10px;
  line-height: 1.6;
}

.admin-error {
  border-color: #eed9d3;
  background: #fcf3f0;
  color: #994e42;
}

.admin-state,
.admin-empty {
  padding: 25px;
  border: 1px dashed #d6dfd3;
  color: #7b857c;
  font-size: 10px;
  text-align: center;
}

.admin-content {
  display: grid;
  grid-template-columns: minmax(0, 1.05fr) minmax(300px, 0.95fr);
  align-items: start;
  gap: 18px;
  margin-top: 22px;
}

.admin-content--staff {
  grid-template-columns: minmax(0, 1fr) minmax(270px, 0.8fr);
}

.admin-form-card,
.admin-list-section {
  border: 1px solid #e0e6dd;
  background: #fbfbf8;
}

.admin-section-heading,
.admin-list-heading {
  display: flex;
  align-items: center;
  justify-content: space-between;
  padding: 19px 20px;
  border-bottom: 1px solid #edf0ea;
}

.admin-card-eyebrow {
  margin: 0 0 5px;
  color: #899489;
  font-size: 7px;
}

.admin-section-heading h2,
.admin-list-heading h2 {
  margin: 0;
  color: #314536;
  font-family: 'Playfair Display', Georgia, serif;
  font-size: 22px;
  font-weight: 500;
}

.admin-heading-icon {
  width: 34px;
  height: 34px;
  display: grid;
  place-items: center;
  border-radius: 50%;
  background: #e8eee4;
  color: #476b4d;
  font-size: 20px;
}

.admin-form {
  padding: 18px 20px 20px;
}

.admin-form-grid {
  display: grid;
  grid-template-columns: repeat(2, minmax(0, 1fr));
  gap: 14px 12px;
}

.admin-form-grid label {
  display: grid;
  gap: 6px;
}

.admin-form-grid label > span {
  color: #4b5c4f;
  font-size: 9px;
  font-weight: 600;
}

.admin-form-grid input,
.admin-form-grid select,
.admin-form-grid textarea {
  width: 100%;
  min-height: 36px;
  padding: 8px 10px;
  border: 1px solid #dfe5dc;
  border-radius: 1px;
  outline: 0;
  background: #fff;
  color: #35483a;
  font: inherit;
  font-size: 9px;
}

.admin-form-grid input:focus,
.admin-form-grid select:focus,
.admin-form-grid textarea:focus {
  border-color: #789477;
  box-shadow: 0 0 0 3px rgb(120 148 119 / 13%);
}

.admin-form-grid textarea {
  resize: vertical;
}

.wide-field {
  grid-column: 1 / -1;
}

.admin-form-footer {
  display: flex;
  align-items: center;
  justify-content: space-between;
  gap: 10px;
  margin-top: 18px;
  padding-top: 14px;
  border-top: 1px solid #edf0ea;
}

.admin-form-footer p {
  max-width: 220px;
  margin: 0;
  color: #879087;
  font-size: 8px;
  line-height: 1.6;
}

.admin-form-footer button {
  min-height: 36px;
  display: inline-flex;
  align-items: center;
  gap: 12px;
  padding: 0 12px;
  border: 1px solid #31513c;
  background: #31513c;
  color: #fff;
  cursor: pointer;
  font: inherit;
  font-size: 9px;
  font-weight: 600;
}

.admin-form-footer button:disabled {
  cursor: wait;
  opacity: 0.65;
}

.admin-list-heading h2 span {
  margin-left: 5px;
  color: #879087;
  font-family: 'DM Sans', sans-serif;
  font-size: 9px;
}

.admin-trek-row,
.admin-staff-row {
  min-height: 71px;
  display: flex;
  align-items: center;
  gap: 11px;
  padding: 12px 14px;
  border-bottom: 1px solid #edf0ea;
}

.admin-trek-row:last-child,
.admin-staff-row:last-child {
  border-bottom: 0;
}

.admin-trek-symbol,
.staff-avatar {
  width: 32px;
  height: 32px;
  flex: 0 0 32px;
  display: grid;
  place-items: center;
  border-radius: 50%;
  background: #e8eee4;
  color: #476b4d;
  font-size: 16px;
}

.admin-trek-details,
.staff-details {
  min-width: 0;
  flex: 1;
}

.admin-trek-details h3,
.staff-details h3 {
  margin: 0;
  color: #394c3d;
  font-family: 'Playfair Display', Georgia, serif;
  font-size: 13px;
  font-weight: 500;
}

.admin-trek-details p,
.staff-details p {
  margin: 4px 0 0;
  color: #849084;
  font-size: 8px;
}

.admin-trek-details p span,
.staff-details p span {
  padding: 0 3px;
}

.admin-status {
  padding: 4px 7px;
  border-radius: 20px;
  background: #e7efe5;
  color: #476b4d;
  font-size: 7px;
  font-weight: 600;
}

.admin-status--closed {
  background: #f3edda;
  color: #816d36;
}

.admin-status--completed {
  background: #e4e9e6;
  color: #4e6558;
}

.assignment-control select {
  width: 95px;
  height: 30px;
  padding: 0 5px;
  border: 1px solid #dfe5dc;
  background: white;
  color: #526453;
  font: inherit;
  font-size: 8px;
}

.admin-empty {
  border: 0;
  padding: 28px 18px;
  line-height: 1.7;
}

.staff-avatar {
  font-size: 10px;
  font-weight: 600;
}

.staff-assignment-detail {
  max-width: 110px;
  display: grid;
  gap: 4px;
  text-align: right;
}

.staff-assignment-detail span {
  color: #899489;
  font-size: 6px;
  letter-spacing: 0.75px;
}

.staff-assignment-detail strong {
  overflow: hidden;
  color: #536553;
  font-size: 8px;
  font-weight: 500;
  text-overflow: ellipsis;
  white-space: nowrap;
}

.sr-only {
  position: absolute;
  width: 1px;
  height: 1px;
  padding: 0;
  overflow: hidden;
  clip: rect(0, 0, 0, 0);
  white-space: nowrap;
  border: 0;
}

@media (max-width: 900px) {
  .admin-content,
  .admin-content--staff {
    grid-template-columns: 1fr;
  }
}

@media (max-width: 560px) {
  .admin-header {
    height: 65px;
    padding: 0 5%;
  }

  .admin-header-right > span {
    display: none;
  }

  .admin-main {
    padding: 36px 5% 55px;
  }

  .admin-welcome {
    align-items: flex-start;
    flex-direction: column;
  }

  .admin-welcome h1 {
    font-size: 31px;
  }

  .admin-stats {
    gap: 7px;
  }

  .admin-stats > div {
    padding: 10px;
  }

  .admin-stats > div > span {
    font-size: 6px;
    letter-spacing: 0.3px;
  }

  .admin-tabs {
    gap: 18px;
  }

  .admin-tabs button {
    font-size: 9px;
  }

  .admin-form {
    padding: 16px 13px;
  }

  .admin-section-heading,
  .admin-list-heading {
    padding: 16px 13px;
  }

  .admin-form-grid {
    gap: 12px 8px;
  }

  .admin-form-grid label > span {
    font-size: 8px;
  }

  .admin-form-grid input,
  .admin-form-grid select,
  .admin-form-grid textarea {
    padding: 7px;
    font-size: 8px;
  }

  .admin-form-footer {
    align-items: flex-start;
    flex-direction: column;
  }

  .admin-trek-row,
  .admin-staff-row {
    flex-wrap: wrap;
    gap: 8px;
    padding: 11px;
  }

  .admin-trek-details,
  .staff-details {
    flex-basis: calc(100% - 53px);
  }

  .admin-status {
    margin-left: 40px;
  }

  .assignment-control {
    margin-left: auto;
  }

  .staff-assignment-detail {
    max-width: none;
    flex: 1;
    text-align: left;
  }
}
</style>

<style scoped>
.admin-dashboard,
.admin-header,
.admin-main,
.admin-form-card,
.admin-list-section {
  color: #222;
  font-family: Arial, Helvetica, sans-serif;
}

.admin-dashboard {
  background: #f4f5f0;
}

.admin-header {
  height: 60px;
  padding: 0 5%;
  border-bottom-color: #d7ddd5;
  background: #fff;
}

.admin-brand {
  color: #294b34;
  font-family: Arial, Helvetica, sans-serif;
  font-size: 17px;
  letter-spacing: 0;
}

.admin-brand-mark {
  display: none;
}

.admin-header-right > span,
.admin-eyebrow,
.admin-card-eyebrow,
.admin-stats > div > span {
  color: #566a59;
  font-size: 10px;
  letter-spacing: 0.3px;
}

.admin-header-right button,
.admin-refresh {
  border-radius: 4px;
  background: white;
  color: #294b34;
}

.admin-main {
  max-width: 1040px;
  padding-top: 30px;
}

.admin-welcome h1,
.admin-section-heading h2,
.admin-list-heading h2,
.admin-trek-details h3,
.staff-details h3 {
  color: #294533;
  font-family: Arial, Helvetica, sans-serif;
  font-weight: 700;
  letter-spacing: 0;
}

.admin-welcome h1 {
  font-size: clamp(26px, 4vw, 34px);
}

.admin-welcome h1 em {
  color: #294533;
  font-style: normal;
}

.admin-welcome p,
.admin-form-footer p,
.admin-trek-details p,
.staff-details p {
  color: #657066;
  font-size: 11px;
}

.admin-stats > div,
.admin-form-card,
.admin-list-section {
  border-color: #d7ddd5;
  border-radius: 4px;
  background: #fff;
  box-shadow: none;
}

.admin-stats > div > strong {
  color: #355b3e;
  font-family: Arial, Helvetica, sans-serif;
  font-size: 22px;
  font-weight: 700;
}

.admin-tabs button {
  font-size: 13px;
}

.admin-section-heading h2,
.admin-list-heading h2 {
  font-size: 19px;
}

.admin-heading-icon {
  display: none;
}

.admin-form-grid label > span {
  color: #435347;
  font-size: 11px;
}

.admin-form-grid input,
.admin-form-grid select,
.admin-form-grid textarea {
  border-color: #cfd8ce;
  border-radius: 4px;
  font-size: 12px;
}

.admin-form-footer button,
.admin-actions button {
  border-radius: 4px;
}

.admin-trek-row,
.admin-staff-row {
  min-height: 62px;
}

.admin-trek-symbol,
.staff-avatar {
  border-radius: 4px;
}

.admin-trek-details h3,
.staff-details h3 {
  font-size: 13px;
}

.admin-status {
  border-radius: 4px;
  font-size: 9px;
}

.assignment-control select {
  border-color: #cfd8ce;
  border-radius: 4px;
  font-size: 10px;
}

.admin-notice,
.admin-error {
  border-radius: 4px;
}

@media (max-width: 560px) {
  .admin-header {
    padding: 0 5%;
  }

  .admin-main {
    padding-top: 24px;
  }
}
</style>
