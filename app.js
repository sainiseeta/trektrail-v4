const { createApp, ref, reactive, onMounted } = Vue;

createApp({
    delimiters: ['[[', ']]'],
    setup() {
        // State Management
        const currentUser = ref(null);
        const authMode = ref('login'); // 'login' or 'register'
        const message = ref('');
        const messageType = ref('success');

        // Forms
        const loginForm = reactive({ email: '', password: '' });
        const registerForm = reactive({ username: '', email: '', password: '', full_name: '', phone: '' });

        // Admin State
        const adminTab = ref('overview');
        const adminStats = reactive({ total_treks: 0, total_users: 0, total_staff: 0, total_bookings: 0 });
        const allTreks = ref([]);
        const usersList = ref([]);
        const staffList = ref([]);
        const newTrek = reactive({ name: '', location: '', description: '', difficulty: 'Easy', duration_days: 1, total_slots: 10, start_date: '', end_date: '', assigned_staff_id: null });
        const newStaff = reactive({ full_name: '', email: '', password: '', phone: '' });

        // Staff State
        const staffTreks = ref([]);
        const selectedParticipants = ref(null);

        // User State
        const userTab = ref('explore');
        const treks = ref([]);
        const myBookings = ref([]);
        const filters = reactive({ search: '', difficulty: '' });

        // Helper for Notifications
        const showMessage = (text, type = 'success') => {
            message.value = text;
            messageType.value = type;
            setTimeout(() => { message.value = ''; }, 4000);
        };

        // Check Session / Current User on load
        const checkSession = async () => {
            try {
                const res = await fetch('/api/user/session');
                if (res.ok) {
                    const data = await res.json();
                    currentUser.value = data;
                    loadDashboardData();
                }
            } catch (e) {
                console.error("Session check failed", e);
            }
        };

        // Authentication Methods
        const login = async () => {
            try {
                const res = await fetch('/api/login', {
                    method: 'POST',
                    headers: { 'Content-Type': 'application/json' },
                    body: JSON.stringify(loginForm)
                });
                const data = await res.json();
                if (res.ok) {
                    currentUser.value = data;
                    showMessage('Logged in successfully!');
                    loadDashboardData();
                } else {
                    showMessage(data.error || 'Login failed', 'error');
                }
            } catch (e) {
                showMessage('Network error during login', 'error');
            }
        };

        const register = async () => {
            try {
                const res = await fetch('/api/register', {
                    method: 'POST',
                    headers: { 'Content-Type': 'application/json' },
                    body: JSON.stringify(registerForm)
                });
                const data = await res.json();
                if (res.ok) {
                    showMessage('Registration successful! Please log in.');
                    authMode.value = 'login';
                } else {
                    showMessage(data.error || 'Registration failed', 'error');
                }
            } catch (e) {
                showMessage('Network error during registration', 'error');
            }
        };

        const logout = async () => {
            await fetch('/api/logout', { method: 'POST' });
            currentUser.value = null;
            showMessage('Logged out successfully.');
        };

        const resetView = () => {
            if (currentUser.value) loadDashboardData();
        };

        // Load Dashboard Data based on role
        const loadDashboardData = () => {
            if (!currentUser.value) return;
            if (currentUser.value.role === 'admin') {
                fetchAdminData();
            } else if (currentUser.value.role === 'staff') {
                fetchStaffTreks();
            } else {
                fetchTreks();
                fetchMyBookings();
            }
        };

        // Admin Functions
        const fetchAdminData = async () => {
            try {
                const statsRes = await fetch('/api/admin/stats');
                if (statsRes.ok) Object.assign(adminStats, await statsRes.json());

                const treksRes = await fetch('/api/admin/treks');
                if (treksRes.ok) allTreks.value = await treksRes.json();

                const staffRes = await fetch('/api/admin/staff');
                if (staffRes.ok) staffList.value = await staffRes.json();

                const usersRes = await fetch('/api/admin/users');
                if (usersRes.ok) usersList.value = await usersRes.json();
            } catch (e) { console.error(e); }
        };

        const createTrek = async () => {
            const res = await fetch('/api/admin/treks', {
                method: 'POST',
                headers: { 'Content-Type': 'application/json' },
                body: JSON.stringify(newTrek)
            });
            if (res.ok) {
                showMessage('Trek created successfully!');
                fetchAdminData();
                Object.keys(newTrek).forEach(k => newTrek[k] = k === 'difficulty' ? 'Easy' : k === 'duration_days' || k === 'total_slots' ? 1 : null);
            } else {
                const data = await res.json();
                showMessage(data.error || 'Failed to create trek', 'error');
            }
        };

        const createStaff = async () => {
            const res = await fetch('/api/admin/staff', {
                method: 'POST',
                headers: { 'Content-Type': 'application/json' },
                body: JSON.stringify(newStaff)
            });
            if (res.ok) {
                showMessage('Trek Staff registered successfully!');
                fetchAdminData();
                newStaff.full_name = ''; newStaff.email = ''; newStaff.password = ''; newStaff.phone = '';
            } else {
                const data = await res.json();
                showMessage(data.error || 'Failed to register staff', 'error');
            }
        };

        const toggleUserStatus = async (userId) => {
            const res = await fetch(`/api/admin/user/${userId}/toggle-status`, { method: 'POST' });
            if (res.ok) {
                showMessage('User status updated successfully.');
                fetchAdminData();
            }
        };

        // Staff Functions
        const fetchStaffTreks = async () => {
            const res = await fetch('/api/staff/treks');
            if (res.ok) staffTreks.value = await res.json();
        };

        const updateStaffTrek = async (trek) => {
            const res = await fetch(`/api/staff/trek/${trek.id}`, {
                method: 'PUT',
                headers: { 'Content-Type': 'application/json' },
                body: JSON.stringify({ status: trek.status, available_slots: trek.available_slots })
            });
            if (res.ok) showMessage('Trek updated successfully!');
            else showMessage('Failed to update trek', 'error');
        };

        const viewParticipants = async (trekId) => {
            const res = await fetch(`/api/staff/trek/${trekId}/participants`);
            if (res.ok) selectedParticipants.value = await res.json();
        };

        // User Functions
        const fetchTreks = async () => {
            const params = new URLSearchParams();
            if (filters.search) params.append('search', filters.search);
            if (filters.difficulty) params.append('difficulty', filters.difficulty);

            const res = await fetch(`/api/treks?${params.toString()}`);
            if (res.ok) treks.value = await res.json();
        };

        const bookTrek = async (trekId) => {
            const res = await fetch('/api/bookings', {
                method: 'POST',
                headers: { 'Content-Type': 'application/json' },
                body: JSON.stringify({ trek_id: trekId })
            });
            if (res.ok) {
                showMessage('Trek booked successfully!');
                fetchTreks();
                fetchMyBookings();
            } else {
                const data = await res.json();
                showMessage(data.error || 'Booking failed', 'error');
            }
        };

        const fetchMyBookings = async () => {
            const res = await fetch('/api/bookings');
            if (res.ok) myBookings.value = await res.json();
        };

        const cancelBooking = async (bookingId) => {
            const res = await fetch(`/api/bookings/${bookingId}/cancel`, { method: 'POST' });
            if (res.ok) {
                showMessage('Booking cancelled successfully.');
                fetchMyBookings();
                fetchTreks();
            } else {
                showMessage('Failed to cancel booking', 'error');
            }
        };

        const exportBookingsCSV = () => {
            window.location.href = '/api/export/bookings';
        };

        onMounted(() => {
            checkSession();
        });

        return {
            currentUser, authMode, message, messageType,
            loginForm, registerForm, login, register, logout, resetView,
            adminTab, adminStats, allTreks, usersList, staffList, newTrek, newStaff,
            createTrek, createStaff, toggleUserStatus,
            staffTreks, selectedParticipants, updateStaffTrek, viewParticipants,
            userTab, treks, myBookings, filters, fetchTreks, bookTrek, cancelBooking, exportBookingsCSV
        };
    }
}).mount('#app');