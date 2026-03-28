document.addEventListener('DOMContentLoaded', () => {
    const datePicker = document.getElementById('date-picker');
    const slotsContainer = document.getElementById('slots-container');
    const slotsLoading = document.getElementById('slots-loading');
    const slotsEmpty = document.getElementById('slots-empty');
    const devInitBtn = document.getElementById('dev-init-btn');
    
    // Multi-slot elements
    const actionBar = document.getElementById('booking-action-bar');
    const selectedCount = document.getElementById('selected-count');
    const bookSelectedBtn = document.getElementById('book-selected-btn');
    let selectedSlots = new Set();
    
    // Modal elements
    const modal = document.getElementById('booking-modal');
    const modalConfirm = document.getElementById('modal-confirm');
    const modalCancel = document.getElementById('modal-cancel');
    const modalSlotTime = document.getElementById('modal-slot-time');
    
    // Set today's date as default
    const today = new Date().toISOString().split('T')[0];
    datePicker.value = today;
    
    // Initial fetch
    fetchSlots(today);

    // Event listeners
    datePicker.addEventListener('change', (e) => {
        if (e.target.value) {
            fetchSlots(e.target.value);
        }
    });

    devInitBtn.addEventListener('click', () => {
        const dateStr = datePicker.value;
        if (!dateStr) return;
        
        devInitBtn.disabled = true;
        devInitBtn.textContent = 'Generating...';
        
        fetch('/api/slots/initialize', {
            method: 'POST',
            headers: { 'Content-Type': 'application/json' },
            body: JSON.stringify({ date: dateStr })
        })
        .then(async res => {
            const data = await res.json();
            if (!res.ok || data.status === 'error') {
                throw new Error(data.message || 'Error generating slots');
            }
            return data;
        })
        .then(data => {
            showToast('Slots generated successfully', 'success');
            fetchSlots(dateStr);
        })
        .catch(err => {
            showToast(err.message || 'Failed to generate slots', 'error');
        })
        .finally(() => {
            devInitBtn.disabled = false;
            devInitBtn.textContent = 'Dev: Generate Slots for Date';
        });
    });

    modalCancel.addEventListener('click', closeModal);
    
    bookSelectedBtn.addEventListener('click', () => {
        if (selectedSlots.size === 0) return;
        
        // Show modal with all selected times
        const timesHtml = Array.from(selectedSlots).sort().map(s => {
            const timePart = s.split(' ')[1];
            const [hours, minutes] = timePart.split(':');
            const dateObj = new Date();
            dateObj.setHours(parseInt(hours, 10), parseInt(minutes, 10));
            return dateObj.toLocaleTimeString([], { hour: 'numeric', minute: '2-digit' });
        }).join('<br>');
        
        modalSlotTime.innerHTML = timesHtml;
        modal.classList.remove('hidden');
    });

    modalConfirm.addEventListener('click', () => {
        if (selectedSlots.size === 0) return;
        
        modalConfirm.disabled = true;
        modalConfirm.textContent = 'Booking...';
        
        fetch('/api/slots/book', {
            method: 'POST',
            headers: { 'Content-Type': 'application/json' },
            body: JSON.stringify({ slot_times: Array.from(selectedSlots) })
        })
        .then(res => res.json())
        .then(data => {
            if (data.status === 'success') {
                showToast('Booking confirmed!', 'success');
                fetchSlots(datePicker.value);
            } else {
                showToast(data.message || 'Failed to book slot', 'error');
                fetchSlots(datePicker.value); // refresh to sync state
            }
        })
        .catch(err => {
            showToast('Network error while booking', 'error');
        })
        .finally(() => {
            modalConfirm.disabled = false;
            modalConfirm.textContent = 'Confirm Booking';
            closeModal();
        });
    });

    // Functions
    function fetchSlots(dateStr) {
        slotsContainer.innerHTML = '';
        slotsLoading.classList.remove('hidden');
        slotsEmpty.classList.add('hidden');
        
        // Clear selections on fetch
        selectedSlots.clear();
        updateActionBar();

        fetch(`/api/slots?date=${dateStr}`)
            .then(res => res.text())
            .then(text => {
                try {
                    return JSON.parse(text);
                } catch(e) {
                    console.error('Failed to parse slots JSON, server returned:', text);
                    return [];
                }
            })
            .then(slots => {
                slotsLoading.classList.add('hidden');
                
                if (!slots || slots.length === 0) {
                    slotsEmpty.classList.remove('hidden');
                    return;
                }

                renderSlots(slots);
            })
            .catch(err => {
                slotsLoading.classList.add('hidden');
                slotsEmpty.classList.remove('hidden');
                slotsEmpty.textContent = 'Error loading slots. Ensure server is running.';
                console.error(err);
            });
    }

    function renderSlots(slots) {
        // Sort slots by time
        slots.forEach(slot => {
            const btn = document.createElement('button');
            
            // Format time extract from YYYY-MM-DD HH:MM:SS
            const timePart = slot.slot_time.split(' ')[1];
            const [hours, minutes] = timePart.split(':');
            const dateObj = new Date();
            dateObj.setHours(parseInt(hours, 10), parseInt(minutes, 10));
            const formatTime = dateObj.toLocaleTimeString([], { hour: 'numeric', minute: '2-digit' });

            btn.textContent = formatTime;
            btn.className = `slot-btn ${slot.is_booked ? 'booked' : ''}`;
            
            if (slot.is_booked) {
                btn.disabled = true;
            } else {
                btn.addEventListener('click', () => toggleSlot(slot.slot_time, btn));
            }
            
            slotsContainer.appendChild(btn);
        });
    }

    function toggleSlot(fullTimeStr, btnElem) {
        if (selectedSlots.has(fullTimeStr)) {
            selectedSlots.delete(fullTimeStr);
            btnElem.classList.remove('selected');
        } else {
            selectedSlots.add(fullTimeStr);
            btnElem.classList.add('selected');
        }
        updateActionBar();
    }

    function updateActionBar() {
        if (selectedSlots.size > 0) {
            actionBar.classList.remove('hidden');
            selectedCount.textContent = `${selectedSlots.size} slot${selectedSlots.size > 1 ? 's' : ''} selected`;
        } else {
            actionBar.classList.add('hidden');
        }
    }

    function closeModal() {
        modal.classList.add('hidden');
        // We do not clear selection here, so user can edit if they cancel
    }

    function showToast(message, type = 'success') {
        const container = document.getElementById('toast-container');
        const toast = document.createElement('div');
        toast.className = `toast ${type}`;
        toast.textContent = message;
        
        container.appendChild(toast);
        
        // Remove after 3 seconds
        setTimeout(() => {
            toast.style.opacity = '0';
            toast.style.transform = 'translateY(10px)';
            toast.style.transition = 'all 0.3s ease';
            setTimeout(() => toast.remove(), 300);
        }, 3000);
    }
});
