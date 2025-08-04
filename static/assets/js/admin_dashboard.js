// Admin Dashboard JavaScript
document.addEventListener('DOMContentLoaded', function() {
    console.log('Admin Dashboard loaded');
    
    // Initialize dashboard components
    initializeFilters();
    initializeModals();
    initializeTooltips();
    initializeCounters();
    initializeRealTimeUpdates();
    
    // Auto-refresh dashboard data every 5 minutes
    setInterval(refreshDashboardData, 300000);
});

// User Management Functions
function filterUsers(status, element) {
    // Update active filter button
    document.querySelectorAll('.filter-buttons .btn').forEach(btn => {
        btn.classList.remove('active');
    });
    element.classList.add('active');
    
    // Filter user rows
    const userRows = document.querySelectorAll('.user-row');
    userRows.forEach(row => {
        const rowStatus = row.getAttribute('data-status');
        if (status === 'all' || rowStatus === status) {
            row.style.display = '';
            row.classList.add('fade-in');
        } else {
            row.style.display = 'none';
            row.classList.remove('fade-in');
        }
    });
    
    // Update filter count
    const visibleRows = document.querySelectorAll('.user-row[style=""], .user-row:not([style])').length;
    showNotification(`Showing ${visibleRows} ${status === 'all' ? '' : status} users`, 'info');
}

function filterBookings(status, element) {
    // Update active filter button
    document.querySelectorAll('#bookings-section .filter-buttons .btn').forEach(btn => {
        btn.classList.remove('active');
    });
    element.classList.add('active');
    
    // Filter booking rows
    const bookingRows = document.querySelectorAll('.booking-row');
    bookingRows.forEach(row => {
        const rowStatus = row.getAttribute('data-status');
        if (status === 'all' || rowStatus === status) {
            row.style.display = '';
            row.classList.add('fade-in');
        } else {
            row.style.display = 'none';
            row.classList.remove('fade-in');
        }
    });
    
    // Update filter count
    const visibleRows = document.querySelectorAll('.booking-row[style=""], .booking-row:not([style])').length;
    showNotification(`Showing ${visibleRows} ${status === 'all' ? '' : status} bookings`, 'info');
}

function approveUser(userId, username) {
    if (!confirm(`Are you sure you want to approve user "${username}"?`)) {
        return;
    }
    
    const button = event.target.closest('button');
    const originalContent = button.innerHTML;
    
    // Show loading state
    button.innerHTML = '<i class="bi bi-spinner-border spinner-border-sm"></i>';
    button.disabled = true;
    
    fetch(`/admin/approve-user/${userId}/`, {
        method: 'POST',
        headers: {
            'X-CSRFToken': getCsrfToken(),
            'Content-Type': 'application/json',
        }
    })
    .then(response => response.json())
    .then(data => {
        if (data.success) {
            showNotification(data.message, 'success');
            // Update UI
            const row = button.closest('tr');
            const statusBadge = row.querySelector('.badge');
            statusBadge.className = 'badge bg-success';
            statusBadge.textContent = 'Active';
            
            // Remove approve button
            button.remove();
            
            // Update row data attribute
            row.setAttribute('data-status', 'active');
            
            // Update stats
            updateUserStats();
        } else {
            showNotification(data.error || 'Failed to approve user', 'error');
            button.innerHTML = originalContent;
            button.disabled = false;
        }
    })
    .catch(error => {
        console.error('Error:', error);
        showNotification('An error occurred while approving user', 'error');
        button.innerHTML = originalContent;
        button.disabled = false;
    });
}

function toggleUserStatus(userId, username, isActive) {
    const action = isActive ? 'deactivate' : 'approve';
    const actionText = isActive ? 'deactivate' : 'approve';
    
    if (!confirm(`Are you sure you want to ${actionText} user "${username}"?`)) {
        return;
    }
    
    const button = event.target.closest('button');
    const originalContent = button.innerHTML;
    
    // Show loading state
    button.innerHTML = '<i class="bi bi-spinner-border spinner-border-sm"></i>';
    button.disabled = true;
    
    fetch(`/admin/toggle-user-status/${userId}/`, {
        method: 'POST',
        headers: {
            'X-CSRFToken': getCsrfToken(),
            'Content-Type': 'application/json',
        },
        body: JSON.stringify({ action: action })
    })
    .then(response => response.json())
    .then(data => {
        if (data.success) {
            showNotification(data.message, 'success');
            // Reload page to reflect changes
            setTimeout(() => location.reload(), 1500);
        } else {
            showNotification(data.error || `Failed to ${actionText} user`, 'error');
            button.innerHTML = originalContent;
            button.disabled = false;
        }
    })
    .catch(error => {
        console.error('Error:', error);
        showNotification(`An error occurred while ${actionText}ing user`, 'error');
        button.innerHTML = originalContent;
        button.disabled = false;
    });
}

function deleteBooking(bookingId) {
    if (!confirm('Are you sure you want to delete this booking? This action cannot be undone.')) {
        return;
    }
    
    const button = event.target.closest('button');
    const originalContent = button.innerHTML;
    
    // Show loading state
    button.innerHTML = '<i class="bi bi-spinner-border spinner-border-sm"></i>';
    button.disabled = true;
    
    fetch(`/admin/delete-booking/${bookingId}/`, {
        method: 'POST',
        headers: {
            'X-CSRFToken': getCsrfToken(),
        }
    })
    .then(response => {
        if (response.ok) {
            showNotification('Booking deleted successfully', 'success');
            // Remove row from table
            const row = button.closest('tr');
            row.style.transition = 'opacity 0.3s ease';
            row.style.opacity = '0';
            setTimeout(() => row.remove(), 300);
            
            // Update stats
            updateBookingStats();
        } else {
            throw new Error('Failed to delete booking');
        }
    })
    .catch(error => {
        console.error('Error:', error);
        showNotification('Failed to delete booking', 'error');
        button.innerHTML = originalContent;
        button.disabled = false;
    });
}

// Gallery Management Functions
function filterGallery() {
    const eventTypeFilter = document.getElementById('eventTypeFilter');
    const selectedType = eventTypeFilter.value;
    const galleryItems = document.querySelectorAll('.gallery-item');
    
    galleryItems.forEach(item => {
        const itemType = item.getAttribute('data-event-type');
        if (!selectedType || itemType === selectedType) {
            item.style.display = 'block';
            item.classList.add('fade-in');
        } else {
            item.style.display = 'none';
            item.classList.remove('fade-in');
        }
    });
}

function openUploadModal() {
    const modal = new bootstrap.Modal(document.getElementById('uploadModal'));
    modal.show();
}

function viewImage(imageUrl, title) {
    const modal = document.getElementById('imagePreviewModal');
    const modalImage = modal.querySelector('.modal-body img');
    const modalTitle = modal.querySelector('.modal-title');
    
    modalImage.src = imageUrl;
    modalTitle.textContent = title || 'Image Preview';
    
    const bsModal = new bootstrap.Modal(modal);
    bsModal.show();
}

function deleteImage(imageId) {
    if (!confirm('Are you sure you want to delete this image?')) {
        return;
    }
    
    fetch(`/admin/delete-gallery-image/${imageId}/`, {
        method: 'DELETE',
        headers: {
            'X-CSRFToken': getCsrfToken(),
        }
    })
    .then(response => response.json())
    .then(data => {
        if (data.success) {
            showNotification('Image deleted successfully', 'success');
            // Remove image from gallery
            const imageItem = document.querySelector(`[onclick="deleteImage(${imageId})"]`).closest('.gallery-item');
            imageItem.style.transition = 'opacity 0.3s ease';
            imageItem.style.opacity = '0';
            setTimeout(() => imageItem.remove(), 300);
        } else {
            showNotification('Failed to delete image', 'error');
        }
    })
    .catch(error => {
        console.error('Error:', error);
        showNotification('An error occurred while deleting image', 'error');
    });
}

// Utility Functions
function getCsrfToken() {
    return document.querySelector('[name=csrfmiddlewaretoken]')?.value || 
           document.querySelector('meta[name="csrf-token"]')?.getAttribute('content') ||
           '';
}

function showNotification(message, type = 'info') {
    // Remove existing notifications
    const existingNotifications = document.querySelectorAll('.admin-notification');
    existingNotifications.forEach(notification => notification.remove());
    
    // Create notification element
    const notification = document.createElement('div');
    notification.className = `admin-notification alert alert-${getBootstrapClass(type)} alert-dismissible fade show`;
    notification.style.cssText = `
        position: fixed;
        top: 20px;
        right: 20px;
        z-index: 9999;
        min-width: 300px;
        box-shadow: 0 10px 15px -3px rgb(0 0 0 / 0.1);
    `;
    
    notification.innerHTML = `
        <div class="d-flex align-items-center">
            <i class="bi bi-${getNotificationIcon(type)} me-2"></i>
            <span>${message}</span>
        </div>
        <button type="button" class="btn-close" data-bs-dismiss="alert"></button>
    `;
    
    document.body.appendChild(notification);
    
    // Auto remove after 5 seconds
    setTimeout(() => {
        if (notification.parentNode) {
            notification.classList.remove('show');
            setTimeout(() => notification.remove(), 150);
        }
    }, 5000);
}

function getBootstrapClass(type) {
    const typeMap = {
        'success': 'success',
        'error': 'danger',
        'warning': 'warning',
        'info': 'info'
    };
    return typeMap[type] || 'info';
}

function getNotificationIcon(type) {
    const iconMap = {
        'success': 'check-circle-fill',
        'error': 'exclamation-triangle-fill',
        'warning': 'exclamation-triangle-fill',
        'info': 'info-circle-fill'
    };
    return iconMap[type] || 'info-circle-fill';
}

function initializeFilters() {
    // Add event listeners to filter buttons
    const filterButtons = document.querySelectorAll('.filter-buttons .btn');
    filterButtons.forEach(button => {
        button.addEventListener('click', function(e) {
            e.preventDefault();
            const onclick = this.getAttribute('onclick');
            if (onclick) {
                eval(onclick);
            }
        });
    });
}

function initializeModals() {
    // Initialize Bootstrap modals
    const modals = document.querySelectorAll('.modal');
    modals.forEach(modal => {
        new bootstrap.Modal(modal);
    });
}

function initializeTooltips() {
    // Initialize Bootstrap tooltips
    const tooltipTriggerList = [].slice.call(document.querySelectorAll('[data-bs-toggle="tooltip"], [title]'));
    tooltipTriggerList.map(function (tooltipTriggerEl) {
        return new bootstrap.Tooltip(tooltipTriggerEl);
    });
}

function initializeCounters() {
    // Animate number counters
    const counters = document.querySelectorAll('.stat-number');
    const observerOptions = {
        threshold: 0.7
    };
    
    const observer = new IntersectionObserver((entries) => {
        entries.forEach(entry => {
            if (entry.isIntersecting) {
                animateCounter(entry.target);
                observer.unobserve(entry.target);
            }
        });
    }, observerOptions);
    
    counters.forEach(counter => {
        observer.observe(counter);
    });
}

function animateCounter(element) {
    const target = parseInt(element.textContent.replace(/[^\d]/g, ''));
    const duration = 2000;
    const start = performance.now();
    const prefix = element.textContent.match(/^\D*/)[0];
    const suffix = element.textContent.match(/\D*$/)[0];
    
    function updateCounter(currentTime) {
        const elapsed = currentTime - start;
        const progress = Math.min(elapsed / duration, 1);
        
        const easeOutQuart = 1 - Math.pow(1 - progress, 4);
        const current = Math.floor(easeOutQuart * target);
        
        element.textContent = prefix + current.toLocaleString() + suffix;
        
        if (progress < 1) {
            requestAnimationFrame(updateCounter);
        }
    }
    
    requestAnimationFrame(updateCounter);
}

function initializeRealTimeUpdates() {
    // Check for new data every 30 seconds
    setInterval(() => {
        updateNotificationBadges();
    }, 30000);
}

function updateNotificationBadges() {
    // Update pending user count
    const pendingUsers = document.querySelectorAll('.user-row[data-status="pending"]').length;
    const pendingBookings = document.querySelectorAll('.booking-row[data-status="pending"]').length;
    
    // Update badges if they exist
    const pendingUserBadge = document.querySelector('.pending-users-badge');
    if (pendingUserBadge) {
        pendingUserBadge.textContent = pendingUsers;
        pendingUserBadge.style.display = pendingUsers > 0 ? 'inline-block' : 'none';
    }
    
    const pendingBookingBadge = document.querySelector('.pending-bookings-badge');
    if (pendingBookingBadge) {
        pendingBookingBadge.textContent = pendingBookings;
        pendingBookingBadge.style.display = pendingBookings > 0 ? 'inline-block' : 'none';
    }
}

function refreshDashboardData() {
    fetch('/admin/refresh-dashboard-data/', {
        method: 'GET',
        headers: {
            'X-Requested-With': 'XMLHttpRequest',
        }
    })
    .then(response => response.json())
    .then(data => {
        if (data.success) {
            updateDashboardStats(data.data);
        }
    })
    .catch(error => {
        console.error('Error refreshing dashboard data:', error);
    });
}

function updateDashboardStats(data) {
    // Update stat cards if new data is available
    if (data.newBookings > 0) {
        showNotification(`${data.newBookings} new bookings in the last 30 minutes`, 'info');
    }
    
    if (data.newUsers > 0) {
        showNotification(`${data.newUsers} new users registered in the last hour`, 'info');
    }
    
    // Update pending counts
    const pendingBookingsElement = document.querySelector('.pending-bookings-count');
    if (pendingBookingsElement && data.pendingBookings !== undefined) {
        pendingBookingsElement.textContent = data.pendingBookings;
    }
}

function updateUserStats() {
    // Recalculate user statistics
    const totalUsers = document.querySelectorAll('.user-row').length;
    const activeUsers = document.querySelectorAll('.user-row[data-status="active"]').length;
    const pendingUsers = document.querySelectorAll('.user-row[data-status="pending"]').length;
    
    // Update stat cards
    const totalUsersElement = document.querySelector('.stat-card .stat-number');
    if (totalUsersElement) {
        totalUsersElement.textContent = totalUsers;
    }
    
    const pendingUsersElement = document.querySelector('.stat-card .stat-number');
    if (pendingUsersElement) {
        // Find the pending users stat card specifically
        const pendingCard = [...document.querySelectorAll('.stat-card')].find(card => 
            card.querySelector('.stat-label')?.textContent?.includes('Pending')
        );
        if (pendingCard) {
            pendingCard.querySelector('.stat-number').textContent = pendingUsers;
        }
    }
}

function updateBookingStats() {
    // Recalculate booking statistics
    const totalBookings = document.querySelectorAll('.booking-row').length;
    const confirmedBookings = document.querySelectorAll('.booking-row[data-status="confirmed"]').length;
    const pendingBookings = document.querySelectorAll('.booking-row[data-status="pending"]').length;
    
    // Update mini stats
    const confirmedElement = document.querySelector('.mini-stat h4.text-success');
    if (confirmedElement) {
        confirmedElement.textContent = confirmedBookings;
    }
    
    const pendingElement = document.querySelector('.mini-stat h4.text-warning');
    if (pendingElement) {
        pendingElement.textContent = pendingBookings;
    }
}

// Search functionality
function initializeSearch() {
    const searchInputs = document.querySelectorAll('.search-input');
    
    searchInputs.forEach(input => {
        let searchTimeout;
        
        input.addEventListener('input', function() {
            clearTimeout(searchTimeout);
            const query = this.value.toLowerCase().trim();
            
            searchTimeout = setTimeout(() => {
                filterTableBySearch(this.closest('.admin-section'), query);
            }, 300);
        });
    });
}

function filterTableBySearch(section, query) {
    const rows = section.querySelectorAll('tbody tr:not(.no-results)');
    let visibleCount = 0;
    
    rows.forEach(row => {
        const text = row.textContent.toLowerCase();
        const isVisible = !query || text.includes(query);
        
        row.style.display = isVisible ? '' : 'none';
        if (isVisible) visibleCount++;
    });
    
    // Show/hide no results message
    let noResultsRow = section.querySelector('.no-results-row');
    if (visibleCount === 0 && query) {
        if (!noResultsRow) {
            const tbody = section.querySelector('tbody');
            const colCount = section.querySelectorAll('thead th').length;
            
            noResultsRow = document.createElement('tr');
            noResultsRow.className = 'no-results-row';
            noResultsRow.innerHTML = `
                <td colspan="${colCount}" class="text-center py-4">
                    <i class="bi bi-search text-muted" style="font-size: 2rem;"></i>
                    <p class="text-muted mt-2">No results found for "${query}"</p>
                </td>
            `;
            tbody.appendChild(noResultsRow);
        }
        noResultsRow.style.display = '';
    } else if (noResultsRow) {
        noResultsRow.style.display = 'none';
    }
}

// Table sorting functionality
function initializeTableSorting() {
    const sortableHeaders = document.querySelectorAll('.sortable-header');
    
    sortableHeaders.forEach(header => {
        header.addEventListener('click', function() {
            const table = this.closest('table');
            const columnIndex = Array.from(this.parentNode.children).indexOf(this);
            const currentOrder = this.getAttribute('data-order') || 'asc';
            const newOrder = currentOrder === 'asc' ? 'desc' : 'asc';
            
            // Reset all headers
            sortableHeaders.forEach(h => {
                h.removeAttribute('data-order');
                h.querySelector('.sort-icon')?.remove();
            });
            
            // Set new order
            this.setAttribute('data-order', newOrder);
            const icon = document.createElement('i');
            icon.className = `bi bi-chevron-${newOrder === 'asc' ? 'up' : 'down'} ms-1 sort-icon`;
            this.appendChild(icon);
            
            // Sort table
            sortTable(table, columnIndex, newOrder);
        });
    });
}

function sortTable(table, columnIndex, order) {
    const tbody = table.querySelector('tbody');
    const rows = Array.from(tbody.querySelectorAll('tr:not(.no-results-row)'));
    
    rows.sort((a, b) => {
        const aValue = a.cells[columnIndex]?.textContent.trim() || '';
        const bValue = b.cells[columnIndex]?.textContent.trim() || '';
        
        // Try to parse as numbers
        const aNum = parseFloat(aValue.replace(/[^\d.-]/g, ''));
        const bNum = parseFloat(bValue.replace(/[^\d.-]/g, ''));
        
        let comparison = 0;
        
        if (!isNaN(aNum) && !isNaN(bNum)) {
            comparison = aNum - bNum;
        } else {
            comparison = aValue.localeCompare(bValue);
        }
        
        return order === 'asc' ? comparison : -comparison;
    });
    
    // Reappend sorted rows
    rows.forEach(row => tbody.appendChild(row));
}

// Export functionality
function exportTableData(format, tableId) {
    const table = document.getElementById(tableId);
    const data = extractTableData(table);
    
    switch (format) {
        case 'csv':
            downloadCSV(data, `${tableId}_export.csv`);
            break;
        case 'json':
            downloadJSON(data, `${tableId}_export.json`);
            break;
        default:
            showNotification('Unsupported export format', 'error');
    }
}

function extractTableData(table) {
    const headers = Array.from(table.querySelectorAll('thead th')).map(th => th.textContent.trim());
    const rows = Array.from(table.querySelectorAll('tbody tr:not(.no-results-row)'));
    
    return rows.map(row => {
        const cells = Array.from(row.cells);
        const rowData = {};
        
        headers.forEach((header, index) => {
            rowData[header] = cells[index]?.textContent.trim() || '';
        });
        
        return rowData;
    });
}

function downloadCSV(data, filename) {
    if (data.length === 0) {
        showNotification('No data to export', 'warning');
        return;
    }
    
    const headers = Object.keys(data[0]);
    const csvContent = [
        headers.join(','),
        ...data.map(row => headers.map(header => `"${row[header]}"`).join(','))
    ].join('\n');
    
    downloadFile(csvContent, filename, 'text/csv');
}

function downloadJSON(data, filename) {
    if (data.length === 0) {
        showNotification('No data to export', 'warning');
        return;
    }
    
    const jsonContent = JSON.stringify(data, null, 2);
    downloadFile(jsonContent, filename, 'application/json');
}

function downloadFile(content, filename, mimeType) {
    const blob = new Blob([content], { type: mimeType });
    const url = URL.createObjectURL(blob);
    const link = document.createElement('a');
    
    link.href = url;
    link.download = filename;
    document.body.appendChild(link);
    link.click();
    document.body.removeChild(link);
    URL.revokeObjectURL(url);
    
    showNotification(`File ${filename} downloaded successfully`, 'success');
}

// Keyboard shortcuts
function initializeKeyboardShortcuts() {
    document.addEventListener('keydown', function(e) {
        // Ctrl/Cmd + K for search
        if ((e.ctrlKey || e.metaKey) && e.key === 'k') {
            e.preventDefault();
            const searchInput = document.querySelector('.search-input');
            if (searchInput) {
                searchInput.focus();
            }
        }
        
        // Escape to close modals
        if (e.key === 'Escape') {
            const openModal = document.querySelector('.modal.show');
            if (openModal) {
                const modal = bootstrap.Modal.getInstance(openModal);
                modal?.hide();
            }
        }
    });
}

// Bulk actions
function initializeBulkActions() {
    const selectAllCheckbox = document.getElementById('selectAll');
    const itemCheckboxes = document.querySelectorAll('.item-checkbox');
    const bulkActionButtons = document.querySelectorAll('.bulk-action-btn');
    
    if (selectAllCheckbox) {
        selectAllCheckbox.addEventListener('change', function() {
            itemCheckboxes.forEach(checkbox => {
                checkbox.checked = this.checked;
            });
            updateBulkActionButtons();
        });
    }
    
    itemCheckboxes.forEach(checkbox => {
        checkbox.addEventListener('change', function() {
            updateSelectAllState();
            updateBulkActionButtons();
        });
    });
    
    function updateSelectAllState() {
        const checkedCount = document.querySelectorAll('.item-checkbox:checked').length;
        const totalCount = itemCheckboxes.length;
        
        if (selectAllCheckbox) {
            selectAllCheckbox.indeterminate = checkedCount > 0 && checkedCount < totalCount;
            selectAllCheckbox.checked = checkedCount === totalCount;
        }
    }
    
    function updateBulkActionButtons() {
        const checkedCount = document.querySelectorAll('.item-checkbox:checked').length;
        
        bulkActionButtons.forEach(button => {
            button.disabled = checkedCount === 0;
            const countSpan = button.querySelector('.selected-count');
            if (countSpan) {
                countSpan.textContent = checkedCount;
            }
        });
    }
}

function performBulkAction(action) {
    const selectedItems = Array.from(document.querySelectorAll('.item-checkbox:checked'));
    const selectedIds = selectedItems.map(checkbox => checkbox.value);
    
    if (selectedIds.length === 0) {
        showNotification('Please select items to perform bulk action', 'warning');
        return;
    }
    
    const actionText = action.charAt(0).toUpperCase() + action.slice(1);
    
    if (!confirm(`Are you sure you want to ${action} ${selectedIds.length} selected item(s)?`)) {
        return;
    }
    
    // Show loading state
    const button = event.target.closest('button');
    const originalContent = button.innerHTML;
    button.innerHTML = '<i class="bi bi-spinner-border spinner-border-sm me-1"></i>Processing...';
    button.disabled = true;
    
    fetch(`/admin/bulk-${action}/`, {
        method: 'POST',
        headers: {
            'X-CSRFToken': getCsrfToken(),
            'Content-Type': 'application/json',
        },
        body: JSON.stringify({ ids: selectedIds })
    })
    .then(response => response.json())
    .then(data => {
        if (data.success) {
            showNotification(`${actionText} completed successfully`, 'success');
            setTimeout(() => location.reload(), 1500);
        } else {
            showNotification(data.error || `Failed to ${action} items`, 'error');
        }
    })
    .catch(error => {
        console.error('Error:', error);
        showNotification(`An error occurred during ${action}`, 'error');
    })
    .finally(() => {
        button.innerHTML = originalContent;
        button.disabled = false;
    });
}
// Quick confirm booking function
function quickConfirmBooking(bookingId, customerName) {
    if (confirm(`Confirm wedding booking for ${customerName}?`)) {
        fetch(`/admin/confirm-booking/${bookingId}/`, {
            method: 'POST',
            headers: {
                'X-CSRFToken': document.querySelector('[name=csrfmiddlewaretoken]').value,
                'Content-Type': 'application/json',
            },
            body: JSON.stringify({
                'status': 'confirmed'
            })
        })
        .then(response => response.json())
        .then(data => {
            if (data.success) {
                location.reload();
            } else {
                alert('Error confirming booking: ' + data.error);
            }
        })
        .catch(error => {
            console.error('Error:', error);
            alert('Error confirming booking');
        });
    }
}

// Filter functions
function filterUsers(status, button) {
    // Remove active class from all buttons
    document.querySelectorAll('.filter-buttons button').forEach(btn => {
        btn.classList.remove('active');
    });
    // Add active class to clicked button
    button.classList.add('active');
    
    // Show/hide rows based on status
    document.querySelectorAll('.user-row').forEach(row => {
        if (status === 'all' || row.dataset.status === status) {
            row.style.display = '';
        } else {
            row.style.display = 'none';
        }
    });
}

function filterBookings(status, button) {
    // Remove active class from all buttons
    document.querySelectorAll('#bookings-section .filter-buttons button').forEach(btn => {
        btn.classList.remove('active');
    });
    // Add active class to clicked button
    button.classList.add('active');
    
    // Show/hide rows based on status
    document.querySelectorAll('.booking-row').forEach(row => {
        if (status === 'all' || row.dataset.status === status) {
            row.style.display = '';
        } else {
            row.style.display = 'none';
        }
    });
}

// Highlight wedding inquiries with animation
document.addEventListener('DOMContentLoaded', function() {
    const weddingCards = document.querySelectorAll('.wedding-highlight');
    weddingCards.forEach((card, index) => {
        setTimeout(() => {
            card.style.animation = 'pulse 1s ease-in-out';
        }, index * 200);
    });
});

// Initialize all components when DOM is loaded
document.addEventListener('DOMContentLoaded', function() {
    initializeSearch();
    initializeTableSorting();
    initializeKeyboardShortcuts();
    initializeBulkActions();
    
    // Add smooth scrolling to quick action links
    document.querySelectorAll('a[href^="#"]').forEach(anchor => {
        anchor.addEventListener('click', function(e) {
            e.preventDefault();
            const target = document.querySelector(this.getAttribute('href'));
            if (target) {
                target.scrollIntoView({
                    behavior: 'smooth',
                    block: 'start'
                });
            }
        });
    });
    
    // Initialize lazy loading for images
    if ('IntersectionObserver' in window) {
        const imageObserver = new IntersectionObserver((entries, observer) => {
            entries.forEach(entry => {
                if (entry.isIntersecting) {
                    const img = entry.target;
                    img.src = img.dataset.src;
                    img.classList.remove('lazy');
                    observer.unobserve(img);
                }
            });
        });
        
        document.querySelectorAll('img[data-src]').forEach(img => {
            imageObserver.observe(img);
        });
    }
    
    console.log('Admin Dashboard fully initialized');
});