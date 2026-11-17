<template>
  <main class="dashboard-shell">
    <header class="dashboard-header">
      <RouterLink class="dashboard-brand" to="/">
        <span class="dashboard-brand-mark" aria-hidden="true">⌃</span>
        <span>summit<span>trails</span></span>
      </RouterLink>
      <div class="dashboard-header-right">
        <span class="dashboard-role">TREKKER SPACE</span>
        <button class="logout-button" type="button" @click="logout">Log out <span aria-hidden="true">↗</span></button>
      </div>
    </header>

    <section class="dashboard-main">
      <div class="dashboard-welcome">
        <div>
          <p class="dashboard-eyebrow"><span></span> YOUR ADVENTURE BOARD</p>
          <h1>Make room for <em>outside.</em></h1>
          <p class="dashboard-lead">Find a trail that fits, save your place, and keep your trip details close.</p>
        </div>
        <div class="dashboard-stats">
          <div class="stat-card">
            <span class="stat-value">{{ availableTreks.length }}</span>
            <span class="stat-label">TREKS TO EXPLORE</span>
          </div>
          <div class="stat-card">
            <span class="stat-value">{{ activeBookings.length }}</span>
            <span class="stat-label">YOUR UPCOMING TREKS</span>
          </div>
        </div>
      </div>

      <div class="dashboard-toolbar">
        <div class="dashboard-tabs" role="tablist" aria-label="Your trekking">
          <button
            type="button"
            role="tab"
            :aria-selected="activeTab === 'treks'"
            :class="{ 'is-active': activeTab === 'treks' }"
            @click="activeTab = 'treks'"
          >
            Explore treks
          </button>
          <button
            type="button"
            role="tab"
            :aria-selected="activeTab === 'bookings'"
            :class="{ 'is-active': activeTab === 'bookings' }"
            @click="activeTab = 'bookings'"
          >
            My trips & history <span class="tab-count">{{ bookings.length }}</span>
          </button>
          <button
            type="button"
            role="tab"
            :aria-selected="activeTab === 'profile'"
            :class="{ 'is-active': activeTab === 'profile' }"
            @click="activeTab = 'profile'"
          >
            My profile
          </button>
        </div>
        <button class="refresh-button" type="button" :disabled="isLoading" @click="loadData">
          <span aria-hidden="true">↻</span> Refresh
        </button>
      </div>

      <div v-if="notice" class="dashboard-notice" role="status">{{ notice }}</div>
      <div v-if="errorMessage" class="dashboard-error" role="alert">{{ errorMessage }}</div>
      <div v-if="isLoading" class="dashboard-state" role="status">Finding the latest trek details…</div>

      <template v-else-if="activeTab === 'treks'">
        <div class="trek-filters">
          <label class="search-box">
            <span aria-hidden="true">⌕</span>
            <input v-model.trim="searchText" type="search" placeholder="Search by trek or location" aria-label="Search treks" />
          </label>
          <label class="difficulty-filter">
            <span>Difficulty</span>
            <select v-model="difficultyFilter" aria-label="Filter by difficulty">
              <option value="">All levels</option>
              <option>Easy</option>
              <option>Moderate</option>
              <option>Hard</option>
            </select>
          </label>
          <label class="difficulty-filter">
            <span>Location</span>
            <select v-model="locationFilter" aria-label="Filter by location">
              <option value="">All locations</option>
              <option v-for="location in locations" :key="location" :value="location">
                {{ location }}
              </option>
            </select>
          </label>
          <label class="duration-filter">
            <span>Duration</span>
            <input
              v-model.number="minDuration"
              type="number"
              min="1"
              placeholder="Min days"
              aria-label="Minimum duration in days"
            />
            <span>to</span>
            <input
              v-model.number="maxDuration"
              type="number"
              min="1"
              placeholder="Max days"
              aria-label="Maximum duration in days"
            />
            <span>days</span>
          </label>
        </div>

        <section v-if="filteredTreks.length" class="trek-grid" aria-label="Available treks">
          <article v-for="trek in filteredTreks" :key="trek.id" class="trek-card">
            <div class="trek-card-top">
              <span class="difficulty-pill" :class="'difficulty-' + trek.difficulty.toLowerCase()">{{ trek.difficulty }}</span>
              <span class="slots-label">{{ trek.available_slots }} {{ trek.available_slots === 1 ? 'place' : 'places' }} left</span>
            </div>
            <p class="trek-location"><span aria-hidden="true">⌖</span> {{ trek.location }}</p>
            <h2>{{ trek.name }}</h2>
            <p class="trek-description">{{ trek.description || 'A guided outdoor experience with time to enjoy the route and the views.' }}</p>
            <div class="trek-facts">
              <span><strong>{{ trek.duration }}</strong> {{ trek.duration === 1 ? 'day' : 'days' }}</span>
              <span>{{ formatDate(trek.start_date) }} – {{ formatDate(trek.end_date) }}</span>
            </div>
            <div class="trek-card-footer">
              <span class="staff-assignment">{{ trek.assigned_staff_name ? `Guide: ${trek.assigned_staff_name}` : 'Guide to be announced' }}</span>
              <button
                v-if="bookingForTrek(trek.id)?.status === 'Booked'"
                class="book-button book-button--booked"
                type="button"
                disabled
              >
                Place saved ✓
              </button>
              <button
                v-else
                class="book-button"
                type="button"
                :disabled="trek.available_slots < 1 || busyTrekId === trek.id"
                @click="bookTrek(trek)"
              >
                {{ busyTrekId === trek.id ? 'Saving…' : trek.available_slots < 1 ? 'Fully booked' : 'Book a place' }}
                <span v-if="trek.available_slots > 0" aria-hidden="true">↗</span>
              </button>
            </div>
          </article>
        </section>
        <div v-else class="dashboard-empty">
          <span class="empty-icon" aria-hidden="true">⌁</span>
          <h2>{{ hasFilters ? 'No treks match those filters' : 'New trails are on the way' }}</h2>
          <p>{{ hasFilters ? 'Try another search or adjust your filters.' : 'There are no upcoming treks open for booking right now. Check again soon.' }}</p>
          <button v-if="hasFilters" type="button" @click="clearFilters">Clear filters</button>
        </div>
      </template>

      <section v-else-if="activeTab === 'bookings'" class="booking-list" aria-label="My trips and trekking history">
        <div class="booking-list-heading">
          <div>
            <h2>Booking history</h2>
            <p>Download a CSV copy of your bookings whenever you need it.</p>
          </div>
          <div class="booking-export-actions">
            <button
              type="button"
              :disabled="isExporting || (exportTaskId && !exportReady)"
              @click="requestBookingExport"
            >
              {{
                isExporting
                  ? 'Queueing export…'
                  : exportTaskId && !exportReady
                    ? 'Export in progress…'
                    : 'Export history CSV'
              }}
            </button>
            <button v-if="exportReady" type="button" @click="downloadBookingExport">
              Download CSV
            </button>
          </div>
        </div>
        <p v-if="exportStatusMessage" class="export-status" role="status" aria-live="polite">
          {{ exportStatusMessage }}
        </p>
        <article v-for="booking in bookings" :key="booking.id" class="booking-card">
          <div class="booking-date">
            <span>{{ datePart(booking.trek.start_date).month }}</span>
            <strong>{{ datePart(booking.trek.start_date).day }}</strong>
          </div>
          <div class="booking-information">
            <p class="trek-location">{{ booking.trek.location }}</p>
            <h2>{{ booking.trek.name }}</h2>
            <p>{{ formatDate(booking.trek.start_date) }} – {{ formatDate(booking.trek.end_date) }} <span>·</span> {{ booking.trek.duration }} {{ booking.trek.duration === 1 ? 'day' : 'days' }}</p>
            <p class="booking-record">Booked {{ formatDateTime(booking.booking_date) }} <span>·</span> {{ booking.payment_status || 'Payment pending' }}</p>
            <p class="trek-status-record">Trek status: <strong>{{ booking.trek.status }}</strong></p>
          </div>
          <span class="booking-status" :class="'booking-status--' + booking.status.toLowerCase()">{{ booking.status }}</span>
          <button
            v-if="booking.status === 'Booked'"
            class="cancel-button"
            type="button"
            :disabled="busyBookingId === booking.id"
            @click="cancelBooking(booking)"
          >
            {{ busyBookingId === booking.id ? 'Cancelling…' : 'Cancel booking' }}
          </button>
        </article>
        <div v-if="!bookings.length" class="dashboard-empty">
          <span class="empty-icon" aria-hidden="true">⌁</span>
          <h2>Your trips and history will show up here</h2>
          <p>Current bookings, completed treks, and cancelled bookings will be listed here.</p>
          <button type="button" @click="activeTab = 'treks'">Explore available treks</button>
        </div>
      </section>

      <section v-else class="profile-panel" aria-label="Your profile">
        <div class="profile-heading">
          <p class="dashboard-eyebrow"><span></span> ACCOUNT DETAILS</p>
          <h2>My profile</h2>
          <p>Update your username, email address, or password.</p>
        </div>
        <form class="profile-form" @submit.prevent="updateProfile">
          <label>
            Username
            <input v-model.trim="profileForm.username" maxlength="80" autocomplete="username" required />
          </label>
          <label>
            Email address
            <input v-model.trim="profileForm.email" type="email" maxlength="120" autocomplete="email" required />
          </label>
          <label class="profile-password">
            New password <span>(leave blank to keep your current password)</span>
            <input
              v-model="profileForm.password"
              type="password"
              minlength="8"
              autocomplete="new-password"
              placeholder="At least 8 characters"
            />
          </label>
          <button class="profile-submit" type="submit" :disabled="isSaving">
            {{ isSaving ? 'Saving…' : 'Save profile' }}
          </button>
        </form>
      </section>
    </section>
  </main>
</template>

<script>
import { RouterLink } from 'vue-router'
import api from '@/services/api'

export default {
  name: 'UserDash',
  components: { RouterLink },
  data() {
    return {
      treks: [],
      bookings: [],
      activeTab: 'treks',
      searchText: '',
      difficultyFilter: '',
      locationFilter: '',
      minDuration: '',
      maxDuration: '',
      profileForm: { username: '', email: '', password: '' },
      isLoading: true,
      isSaving: false,
      errorMessage: '',
      notice: '',
      busyTrekId: null,
      busyBookingId: null,
      isExporting: false,
      exportTaskId: null,
      exportReady: false,
      exportStatusMessage: '',
      exportPollTimer: null,
      isUnmounted: false,
    }
  },
  computed: {
    availableTreks() {
      return this.treks
    },
    activeBookings() {
      return this.bookings.filter((booking) => booking.status === 'Booked')
    },
    locations() {
      return [...new Set(this.availableTreks.map((trek) => trek.location))].sort((a, b) =>
        a.localeCompare(b),
      )
    },
    hasFilters() {
      return Boolean(
        this.searchText ||
        this.difficultyFilter ||
        this.locationFilter ||
        this.minDuration ||
        this.maxDuration,
      )
    },
    filteredTreks() {
      const query = this.searchText.toLocaleLowerCase()
      return this.availableTreks.filter((trek) => {
        const matchesText = !query || `${trek.name} ${trek.location}`.toLocaleLowerCase().includes(query)
        const matchesDifficulty = !this.difficultyFilter || trek.difficulty === this.difficultyFilter
        const matchesLocation = !this.locationFilter || trek.location === this.locationFilter
        const matchesMinDuration = !this.minDuration || trek.duration >= this.minDuration
        const matchesMaxDuration = !this.maxDuration || trek.duration <= this.maxDuration
        return (
          matchesText &&
          matchesDifficulty &&
          matchesLocation &&
          matchesMinDuration &&
          matchesMaxDuration
        )
      })
    },
  },
  created() {
    this.loadData()
  },
  beforeUnmount() {
    this.isUnmounted = true
    if (this.exportPollTimer) clearTimeout(this.exportPollTimer)
  },
  methods: {
    async loadData() {
      this.isLoading = true
      this.errorMessage = ''
      try {
        const responses = await Promise.allSettled([
          api.get('/api/treks'),
          api.get('/api/bookings/mine'),
          api.get('/api/profile'),
        ])
        const [treksResponse, bookingsResponse, profileResponse] = responses

        if (treksResponse.status === 'fulfilled') this.treks = treksResponse.value.data
        if (bookingsResponse.status === 'fulfilled') this.bookings = bookingsResponse.value.data
        if (profileResponse.status === 'fulfilled') {
          this.profileForm = {
            username: profileResponse.value.data.username,
            email: profileResponse.value.data.email,
            password: '',
          }
        }

        const failedResponse = responses.find((response) => response.status === 'rejected')
        if (failedResponse) {
          this.errorMessage =
            failedResponse.reason.response?.data?.error || 'Could not load some dashboard data.'
        }
      } catch (error) {
        this.errorMessage = error.response?.data?.error || 'Could not load treks and bookings. Please refresh to try again.'
      } finally {
        this.isLoading = false
      }
    },
    bookingForTrek(trekId) {
      return this.bookings.find((booking) => booking.trek.id === trekId && booking.status === 'Booked')
    },
    async bookTrek(trek) {
      this.busyTrekId = trek.id
      this.errorMessage = ''
      this.notice = ''
      try {
        await api.post(`/api/treks/${trek.id}/bookings`)
        this.notice = `Your place on ${trek.name} is saved.`
        await this.loadData()
      } catch (error) {
        this.errorMessage = error.response?.data?.error || 'We could not save your place. Please try again.'
      } finally {
        this.busyTrekId = null
      }
    },
    async cancelBooking(booking) {
      this.busyBookingId = booking.id
      this.errorMessage = ''
      this.notice = ''
      try {
        await api.delete(`/api/bookings/${booking.id}`)
        this.notice = `Your booking for ${booking.trek.name} has been cancelled.`
        await this.loadData()
      } catch (error) {
        this.errorMessage = error.response?.data?.error || 'We could not cancel this booking. Please try again.'
      } finally {
        this.busyBookingId = null
      }
    },
    async updateProfile() {
      this.isSaving = true
      this.errorMessage = ''
      this.notice = ''
      const payload = {
        username: this.profileForm.username,
        email: this.profileForm.email,
      }
      if (this.profileForm.password) payload.password = this.profileForm.password
      try {
        const response = await api.patch('/api/profile', payload)
        this.profileForm = {
          username: response.data.username,
          email: response.data.email,
          password: '',
        }
        this.notice = 'Your profile has been updated.'
      } catch (error) {
        this.errorMessage = error.response?.data?.error || 'Could not update your profile.'
      } finally {
        this.isSaving = false
      }
    },
    async requestBookingExport() {
      this.isExporting = true
      this.errorMessage = ''
      this.exportReady = false
      this.exportStatusMessage = ''
      this.exportTaskId = null
      if (this.exportPollTimer) clearTimeout(this.exportPollTimer)
      try {
        const response = await api.post('/api/bookings/export')
        if (this.isUnmounted) return
        if (response.headers['content-type']?.includes('text/csv')) {
          this.saveExportFile(response.data)
          this.exportStatusMessage = 'Your booking history CSV has been downloaded.'
          return
        }
        this.exportTaskId = response.data.task_id
        this.isUnmounted = false
        this.exportStatusMessage = 'Your export is queued. This page will notify you when it is ready.'
        this.pollBookingExport(this.exportTaskId)
      } catch (error) {
        this.errorMessage = error.response?.data?.error || 'Could not queue your booking export.'
      } finally {
        this.isExporting = false
      }
    },
    async pollBookingExport(taskId) {
      try {
        const response = await api.get(`/api/bookings/export/${encodeURIComponent(taskId)}`)
        if (this.isUnmounted || taskId !== this.exportTaskId) return
        if (response.data.status === 'SUCCESS' && response.data.ready) {
          this.exportReady = true
          this.exportStatusMessage = `Your CSV export is ready (${response.data.row_count} bookings).`
          return
        }
        if (response.data.status === 'FAILURE') {
          this.exportStatusMessage = response.data.error || 'The export could not be generated.'
          this.exportTaskId = null
          return
        }
        this.exportStatusMessage = 'Your export is being prepared…'
        this.exportPollTimer = setTimeout(() => this.pollBookingExport(taskId), 1500)
      } catch (error) {
        if (this.isUnmounted) return
        this.errorMessage = error.response?.data?.error || 'Could not check the export status.'
        this.exportStatusMessage = ''
        this.exportTaskId = null
      }
    },
    async downloadBookingExport() {
      if (!this.exportTaskId || !this.exportReady) return
      try {
        const response = await api.get(
          `/api/bookings/export/${encodeURIComponent(this.exportTaskId)}/download`,
          { responseType: 'blob' },
        )
        this.saveExportFile(response.data)
      } catch (error) {
        this.errorMessage = error.response?.data?.error || 'Could not download your booking export.'
      }
    },
    saveExportFile(data) {
      const csv = data instanceof Blob ? data : new Blob([data], { type: 'text/csv' })
      const objectUrl = URL.createObjectURL(csv)
      const link = document.createElement('a')
      link.href = objectUrl
      link.download = 'trekking-history.csv'
      document.body.appendChild(link)
      link.click()
      link.remove()
      window.setTimeout(() => URL.revokeObjectURL(objectUrl), 1000)
    },
    formatDate(value) {
      const [year, month, day] = value.split('-').map(Number)
      return new Intl.DateTimeFormat(undefined, { month: 'short', day: 'numeric', year: 'numeric' }).format(
        new Date(year, month - 1, day),
      )
    },
    formatDateTime(value) {
      if (!value) return '—'
      return new Intl.DateTimeFormat(undefined, {
        month: 'short',
        day: 'numeric',
        year: 'numeric',
      }).format(new Date(value))
    },
    datePart(value) {
      const [year, month, day] = value.split('-').map(Number)
      const date = new Date(year, month - 1, day)
      return {
        month: new Intl.DateTimeFormat(undefined, { month: 'short' }).format(date),
        day,
      }
    },
    clearFilters() {
      this.searchText = ''
      this.difficultyFilter = ''
      this.locationFilter = ''
      this.minDuration = ''
      this.maxDuration = ''
    },
    logout() {
      localStorage.removeItem('token')
      localStorage.removeItem('role')
      this.$router.push('/user')
    },
  },
}
</script>

<style scoped>
.dashboard-shell {
  min-height: 100vh;
  background: #f5f5f0;
  color: #25352b;
  font-family: 'DM Sans', sans-serif;
}

.dashboard-header {
  height: 76px;
  display: flex;
  align-items: center;
  justify-content: space-between;
  padding: 0 max(6%, calc((100% - 1160px) / 2));
  border-bottom: 1px solid #e4e8df;
  background: #fbfbf8;
}

.dashboard-brand {
  display: inline-flex;
  align-items: center;
  gap: 9px;
  color: #203b2c;
  font-size: 17px;
  font-weight: 700;
  letter-spacing: -0.7px;
  text-decoration: none;
}

.dashboard-brand > span:last-child > span {
  color: #7d8a7f;
  font-weight: 500;
}

.dashboard-brand-mark {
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

.dashboard-header-right {
  display: flex;
  align-items: center;
  gap: 25px;
}

.dashboard-role,
.dashboard-eyebrow,
.stat-label {
  color: #778578;
  font-size: 8px;
  font-weight: 600;
  letter-spacing: 1.35px;
}

.logout-button,
.refresh-button {
  display: inline-flex;
  align-items: center;
  gap: 8px;
  padding: 9px 12px;
  border: 1px solid #dce3d9;
  border-radius: 2px;
  background: transparent;
  color: #425747;
  cursor: pointer;
  font: inherit;
  font-size: 10px;
  font-weight: 600;
}

.dashboard-main {
  max-width: 1160px;
  margin: 0 auto;
  padding: 58px 30px 80px;
}

.dashboard-welcome {
  display: flex;
  align-items: flex-end;
  justify-content: space-between;
  gap: 30px;
}

.dashboard-eyebrow {
  display: flex;
  align-items: center;
  gap: 9px;
  margin: 0 0 13px;
}

.dashboard-eyebrow > span {
  width: 22px;
  height: 1px;
  background: #718d70;
}

.dashboard-welcome h1 {
  margin: 0;
  color: #26372c;
  font-family: 'Playfair Display', Georgia, serif;
  font-size: clamp(33px, 4vw, 47px);
  font-weight: 500;
  letter-spacing: -1.6px;
}

.dashboard-welcome h1 em {
  color: #718c6c;
  font-weight: 500;
}

.dashboard-lead {
  margin: 12px 0 0;
  color: #778078;
  font-size: 11px;
  line-height: 1.7;
}

.dashboard-stats {
  display: flex;
  gap: 10px;
}

.stat-card {
  min-width: 138px;
  display: grid;
  gap: 6px;
  padding: 13px 16px;
  border: 1px solid #e0e6dc;
  background: #fbfbf8;
}

.stat-value {
  color: #355b3e;
  font-family: 'Playfair Display', Georgia, serif;
  font-size: 25px;
}

.stat-label {
  font-size: 7px;
  letter-spacing: 0.9px;
}

.dashboard-toolbar {
  display: flex;
  align-items: center;
  justify-content: space-between;
  margin-top: 46px;
  border-bottom: 1px solid #dfe5dc;
}

.dashboard-tabs {
  display: flex;
  gap: 25px;
}

.dashboard-tabs button {
  position: relative;
  display: inline-flex;
  align-items: center;
  gap: 7px;
  padding: 0 0 14px;
  border: 0;
  background: transparent;
  color: #7a847b;
  cursor: pointer;
  font: inherit;
  font-size: 11px;
}

.dashboard-tabs button.is-active {
  color: #31513c;
  font-weight: 700;
}

.dashboard-tabs button.is-active::after {
  position: absolute;
  right: 0;
  bottom: -1px;
  left: 0;
  height: 2px;
  background: #597b5b;
  content: '';
}

.tab-count {
  padding: 2px 6px;
  border-radius: 12px;
  background: #e8eee4;
  color: #48634b;
  font-size: 8px;
}

.refresh-button {
  margin-bottom: 7px;
  padding: 7px 10px;
}

.refresh-button:disabled {
  cursor: wait;
  opacity: 0.6;
}

.trek-filters {
  display: flex;
  align-items: center;
  justify-content: space-between;
  gap: 15px;
  margin: 21px 0;
}

.search-box {
  width: min(340px, 100%);
  height: 39px;
  display: flex;
  align-items: center;
  gap: 9px;
  padding: 0 12px;
  border: 1px solid #e0e5dc;
  background: #fbfbf8;
  color: #7b897b;
}

.search-box > span {
  font-size: 21px;
}

.search-box input {
  width: 100%;
  border: 0;
  outline: 0;
  background: transparent;
  color: #35483a;
  font: inherit;
  font-size: 10px;
}

.difficulty-filter {
  display: flex;
  align-items: center;
  gap: 10px;
  color: #7a847b;
  font-size: 10px;
}

.difficulty-filter select {
  height: 37px;
  padding: 0 10px;
  border: 1px solid #e0e5dc;
  background: #fbfbf8;
  color: #35483a;
  font: inherit;
  font-size: 10px;
}

.duration-filter {
  display: flex;
  align-items: center;
  gap: 7px;
  color: #7a847b;
  font-size: 10px;
}

.duration-filter input {
  width: 82px;
  height: 37px;
  padding: 0 8px;
  border: 1px solid #e0e5dc;
  background: #fbfbf8;
  color: #35483a;
  font: inherit;
  font-size: 10px;
}

.trek-grid {
  display: grid;
  grid-template-columns: repeat(3, minmax(0, 1fr));
  gap: 15px;
}

.trek-card {
  min-height: 267px;
  display: flex;
  flex-direction: column;
  padding: 20px;
  border: 1px solid #e1e6dd;
  background: #fbfbf8;
  transition: border-color 160ms ease, transform 160ms ease;
}

.trek-card:hover {
  transform: translateY(-2px);
  border-color: #aabb9e;
}

.trek-card-top,
.trek-card-footer {
  display: flex;
  align-items: center;
  justify-content: space-between;
  gap: 8px;
}

.difficulty-pill {
  padding: 5px 8px;
  border-radius: 20px;
  background: #e7efe5;
  color: #476b4d;
  font-size: 8px;
  font-weight: 600;
}

.difficulty-moderate {
  background: #f3edda;
  color: #816d36;
}

.difficulty-hard {
  background: #f2e4df;
  color: #965646;
}

.slots-label {
  color: #788478;
  font-size: 8px;
}

.trek-location {
  margin: 17px 0 5px;
  color: #788478;
  font-size: 9px;
}

.trek-location span {
  color: #60805d;
  font-size: 12px;
}

.trek-card h2,
.booking-information h2 {
  margin: 0;
  color: #293a2f;
  font-family: 'Playfair Display', Georgia, serif;
  font-size: 21px;
  font-weight: 500;
  line-height: 1.25;
}

.trek-description {
  display: -webkit-box;
  margin: 9px 0 13px;
  overflow: hidden;
  color: #7a847b;
  font-size: 9px;
  line-height: 1.7;
  -webkit-box-orient: vertical;
  line-clamp: 2;
  -webkit-line-clamp: 2;
}

.trek-facts {
  display: flex;
  flex-wrap: wrap;
  gap: 12px;
  margin-top: auto;
  padding: 11px 0;
  border-top: 1px solid #edf0ea;
  color: #7a847b;
  font-size: 8px;
}

.trek-facts strong {
  color: #455a49;
}

.trek-card-footer {
  margin-top: 6px;
}

.staff-assignment {
  color: #899289;
  font-size: 8px;
}

.book-button {
  display: inline-flex;
  align-items: center;
  gap: 9px;
  padding: 8px 11px;
  border: 1px solid #31513c;
  background: #31513c;
  color: white;
  cursor: pointer;
  font: inherit;
  font-size: 9px;
  font-weight: 600;
}

.book-button:disabled {
  cursor: not-allowed;
  opacity: 0.65;
}

.book-button--booked {
  border-color: #dbe5d8;
  background: #edf3e9;
  color: #466349;
}

.dashboard-notice,
.dashboard-error {
  margin: 17px 0;
  padding: 11px 14px;
  border: 1px solid #d4e3d0;
  background: #f2f7ef;
  color: #38583c;
  font-size: 10px;
  line-height: 1.6;
}

.dashboard-error {
  border-color: #eed9d3;
  background: #fcf3f0;
  color: #994e42;
}

.dashboard-state,
.dashboard-empty {
  padding: 50px 20px;
  color: #7a847b;
  text-align: center;
  font-size: 11px;
}

.dashboard-empty {
  margin-top: 16px;
  border: 1px dashed #d6dfd3;
  background: rgb(251 251 248 / 60%);
}

.empty-icon {
  color: #729170;
  font-size: 28px;
}

.dashboard-empty h2 {
  margin: 10px 0 6px;
  color: #314536;
  font-family: 'Playfair Display', Georgia, serif;
  font-size: 22px;
  font-weight: 500;
}

.dashboard-empty p {
  margin: 0;
  line-height: 1.7;
}

.dashboard-empty button {
  margin-top: 18px;
  padding: 9px 13px;
  border: 1px solid #8ca18a;
  background: transparent;
  color: #38583c;
  cursor: pointer;
  font: inherit;
  font-size: 10px;
}

.booking-list {
  display: grid;
  gap: 10px;
  margin-top: 22px;
}

.booking-card {
  display: grid;
  grid-template-columns: 48px 1fr auto auto;
  align-items: center;
  gap: 17px;
  padding: 15px 18px;
  border: 1px solid #e1e6dd;
  background: #fbfbf8;
}

.booking-list-heading {
  display: flex;
  align-items: center;
  justify-content: space-between;
  gap: 16px;
  margin-bottom: 14px;
}

.booking-list-heading h2 {
  margin: 0;
  color: #294533;
  font-size: 21px;
}

.booking-list-heading p,
.export-status {
  margin: 5px 0 0;
  color: #657066;
  font-size: 11px;
}

.booking-export-actions {
  display: flex;
  flex-wrap: wrap;
  gap: 8px;
}

.booking-export-actions button {
  min-height: 36px;
  padding: 0 12px;
  border: 1px solid #31513c;
  border-radius: 4px;
  background: #31513c;
  color: white;
  cursor: pointer;
  font: inherit;
  font-size: 11px;
}

.booking-export-actions button:disabled {
  cursor: wait;
  opacity: 0.6;
}

.export-status {
  margin-bottom: 12px;
}

.booking-date {
  width: 44px;
  height: 48px;
  display: grid;
  align-content: center;
  justify-items: center;
  border: 1px solid #e1e8dc;
  background: #edf2e9;
  color: #537053;
}

.booking-date span {
  font-size: 8px;
  text-transform: uppercase;
}

.booking-date strong {
  font-family: 'Playfair Display', Georgia, serif;
  font-size: 19px;
  font-weight: 500;
}

.booking-information .trek-location {
  margin: 0 0 3px;
}

.booking-information h2 {
  font-size: 17px;
}

.booking-information > p:last-child {
  margin: 5px 0 0;
  color: #838c83;
  font-size: 8px;
}

.booking-information > p:last-child span {
  padding: 0 4px;
}

.trek-status-record {
  margin: 6px 0 0;
  color: #647064;
  font-size: 10px;
}

.trek-status-record strong {
  color: #31513c;
}

.booking-status {
  padding: 5px 9px;
  border-radius: 20px;
  background: #e7efe5;
  color: #476b4d;
  font-size: 8px;
  font-weight: 600;
}

.booking-status--cancelled {
  background: #f2e4df;
  color: #965646;
}

.booking-status--completed {
  background: #e4e9e6;
  color: #4e6558;
}

.profile-panel {
  max-width: 720px;
  margin: 24px auto 0;
  padding: 24px;
  border: 1px solid #d7ddd5;
  border-radius: 4px;
  background: #fff;
}

.profile-heading h2 {
  margin: 0;
  color: #294533;
  font-size: 22px;
}

.profile-heading > p:last-child {
  margin: 8px 0 20px;
  color: #657066;
  font-size: 12px;
}

.profile-form {
  display: grid;
  grid-template-columns: repeat(2, minmax(0, 1fr));
  gap: 15px;
}

.profile-form label {
  display: grid;
  gap: 6px;
  color: #425747;
  font-size: 11px;
  font-weight: 600;
}

.profile-form input {
  min-height: 39px;
  padding: 8px 10px;
  border: 1px solid #cfd8ce;
  border-radius: 4px;
  color: #25352b;
  font: inherit;
  font-size: 12px;
}

.profile-password {
  grid-column: 1 / -1;
}

.profile-password span {
  color: #788278;
  font-size: 10px;
  font-weight: 400;
}

.profile-submit {
  justify-self: start;
  padding: 10px 14px;
  border: 1px solid #31513c;
  border-radius: 4px;
  background: #31513c;
  color: #fff;
  cursor: pointer;
  font: inherit;
  font-size: 11px;
  font-weight: 600;
}

.profile-submit:disabled {
  cursor: wait;
  opacity: 0.6;
}

.cancel-button {
  padding: 7px 9px;
  border: 1px solid #e4d8d1;
  background: transparent;
  color: #995244;
  cursor: pointer;
  font: inherit;
  font-size: 8px;
}

.cancel-button:disabled {
  cursor: wait;
  opacity: 0.6;
}

@media (max-width: 900px) {
  .trek-grid {
    grid-template-columns: repeat(2, minmax(0, 1fr));
  }

  .dashboard-welcome {
    align-items: flex-start;
    flex-direction: column;
  }
}

@media (max-width: 560px) {
  .dashboard-header {
    height: 65px;
    padding: 0 5%;
  }

  .dashboard-role {
    display: none;
  }

  .dashboard-header-right {
    gap: 0;
  }

  .dashboard-main {
    padding: 37px 5% 55px;
  }

  .dashboard-welcome h1 {
    font-size: 34px;
  }

  .dashboard-stats {
    width: 100%;
  }

  .stat-card {
    flex: 1;
    min-width: 0;
    padding: 11px;
  }

  .stat-label {
    font-size: 6px;
  }

  .dashboard-toolbar {
    margin-top: 31px;
  }

  .dashboard-tabs {
    gap: 16px;
  }

  .dashboard-tabs button {
    font-size: 10px;
  }

  .refresh-button {
    padding: 6px 8px;
    font-size: 9px;
  }

  .trek-filters {
    align-items: stretch;
    flex-direction: column;
    margin: 16px 0;
  }

  .search-box {
    width: 100%;
  }

  .difficulty-filter {
    justify-content: space-between;
  }

  .difficulty-filter select {
    flex: 1;
  }

  .duration-filter {
    flex-wrap: wrap;
    justify-content: space-between;
  }

  .duration-filter input {
    flex: 1;
    min-width: 70px;
  }

  .trek-grid {
    grid-template-columns: 1fr;
  }

  .trek-card {
    min-height: 250px;
  }

  .booking-card {
    grid-template-columns: 43px 1fr auto;
    gap: 10px;
    padding: 13px 10px;
  }

  .booking-status {
    grid-column: 2;
    justify-self: start;
  }

  .cancel-button {
    grid-column: 3;
    grid-row: 2;
  }

  .profile-panel {
    padding: 16px;
  }

  .profile-form {
    grid-template-columns: 1fr;
  }

  .profile-password {
    grid-column: auto;
  }

  .profile-submit {
    grid-column: 1;
  }
}
</style>

<style scoped>
.dashboard-shell,
.dashboard-header,
.dashboard-main,
.trek-card,
.booking-card,
.dashboard-empty {
  color: #222;
  font-family: Arial, Helvetica, sans-serif;
}

.dashboard-shell {
  background: #f4f5f0;
}

.dashboard-header {
  height: 60px;
  padding: 0 5%;
  border-bottom-color: #d7ddd5;
  background: #fff;
}

.dashboard-brand {
  color: #294b34;
  font-family: Arial, Helvetica, sans-serif;
  font-size: 17px;
  letter-spacing: 0;
}

.dashboard-brand-mark {
  display: none;
}

.dashboard-role,
.dashboard-eyebrow,
.stat-label {
  color: #566a59;
  font-size: 10px;
  letter-spacing: 0.3px;
}

.logout-button,
.refresh-button {
  border-color: #bccabc;
  border-radius: 4px;
  background: #fff;
  color: #294b34;
}

.dashboard-main {
  max-width: 1040px;
  padding-top: 32px;
}

.dashboard-welcome h1 {
  color: #294533;
  font-family: Arial, Helvetica, sans-serif;
  font-size: clamp(27px, 4vw, 36px);
  font-weight: 700;
  letter-spacing: 0;
}

.dashboard-welcome h1 em {
  color: #294533;
  font-style: normal;
}

.dashboard-lead,
.trek-description,
.booking-information > p:last-child {
  color: #657066;
  font-size: 12px;
}

.stat-card {
  min-width: 120px;
  border-color: #d7ddd5;
  border-radius: 4px;
  background: #fff;
}

.stat-value,
.trek-card h2,
.booking-information h2,
.dashboard-empty h2 {
  color: #294533;
  font-family: Arial, Helvetica, sans-serif;
  font-weight: 700;
  letter-spacing: 0;
}

.stat-value {
  font-size: 22px;
}

.dashboard-toolbar {
  margin-top: 28px;
}

.dashboard-tabs {
  gap: 18px;
}

.dashboard-tabs button {
  font-size: 13px;
}

.search-box,
.difficulty-filter select {
  border-color: #cfd8ce;
  border-radius: 4px;
  background: white;
}

.trek-card,
.booking-card {
  min-height: 0;
  border-color: #d7ddd5;
  border-radius: 4px;
  background: white;
  box-shadow: none;
}

.trek-card:hover {
  transform: none;
  border-color: #aabb9e;
}

.trek-card h2 {
  font-size: 19px;
}

.trek-location,
.slots-label,
.staff-assignment {
  color: #606b62;
  font-size: 10px;
}

.trek-facts {
  font-size: 10px;
}

.book-button,
.dashboard-empty button {
  border-radius: 4px;
  font-size: 11px;
}

.dashboard-notice,
.dashboard-error {
  border-radius: 4px;
}

.dashboard-empty h2 {
  font-size: 20px;
}

.dashboard-empty p {
  font-size: 12px;
}

.booking-card {
  grid-template-columns: 44px minmax(0, 1fr) auto auto;
}

.booking-date {
  border-radius: 4px;
}

.booking-information h2 {
  font-size: 17px;
}

.cancel-button {
  border-radius: 4px;
  font-size: 10px;
}
</style>
