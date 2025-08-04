// Main JavaScript - Enhanced EventSphere Functionality

document.addEventListener('DOMContentLoaded', function() {
    
    // Initialize all components
    initializeNavbar();
    initializeScrollEffects();
    initializeFormValidation();
    initializeImageLazyLoading();
    initializeSearchFunctionality();
    initializeBookingSystem();
    initializeGalleryManagement();
    initializeNotifications();
    initializePerformanceOptimizations();
    
    // Mobile-specific initializations
    if (window.innerWidth <= 768) {
        initializeMobileOptimizations();
    }
});

// Navbar functionality
function initializeNavbar() {
    const navbar = document.querySelector('.navbar');
    const navbarToggler = document.querySelector('.navbar-toggler');
    const navbarCollapse = document.querySelector('.navbar-collapse');
    
    // Navbar scroll effect
    let lastScrollTop = 0;
    window.addEventListener('scroll', function() {
        const scrollTop = window.pageYOffset || document.documentElement.scrollTop;
        
        if (scrollTop > 100) {
            navbar.classList.add('scrolled');
        } else {
            navbar.classList.remove('scrolled');
        }
        
        // Auto-hide navbar on mobile when scrolling down
        if (window.innerWidth <= 768) {
            if (scrollTop > lastScrollTop && scrollTop > 200) {
                navbar.style.transform = 'translateY(-100%)';
            } else {
                navbar.style.transform = 'translateY(0)';
            }
        }
        
        lastScrollTop = scrollTop <= 0 ? 0 : scrollTop;
    }, { passive: true });
    
    // Close mobile menu when clicking outside
    document.addEventListener('click', function(event) {
        if (navbarCollapse && navbarCollapse.classList.contains('show') && 
            !navbar.contains(event.target)) {
            navbarToggler.click();
        }
    });
    
    // Close mobile menu when clicking on nav links
    document.querySelectorAll('.navbar-nav .nav-link').forEach(link => {
        link.addEventListener('click', function() {
            if (window.innerWidth <= 768 && navbarCollapse.classList.contains('show')) {
                navbarToggler.click();
            }
        });
    });
}

// Scroll effects and animations
function initializeScrollEffects() {
    // Parallax effect for hero section
    const heroSection = document.querySelector('.hero-section');
    if (heroSection) {
        window.addEventListener('scroll', function() {
            const scrolled = window.pageYOffset;
            const rate = scrolled * -0.5;
            heroSection.style.transform = `translateY(${rate}px)`;
        }, { passive: true });
    }
    
    // Counter animation for statistics
    const observeCounters = new IntersectionObserver(function(entries) {
        entries.forEach(entry => {
            if (entry.isIntersecting) {
                animateCounter(entry.target);
                observeCounters.unobserve(entry.target);
            }
        });
    }, { threshold: 0.5 });
    
    document.querySelectorAll('.counter').forEach(counter => {
        observeCounters.observe(counter);
    });
    
    // Smooth reveal animations
    const observeElements = new IntersectionObserver(function(entries) {
        entries.forEach(entry => {
            if (entry.isIntersecting) {
                entry.target.classList.add('animate-in');
                observeElements.unobserve(entry.target);
            }
        });
    }, { threshold: 0.1 });
    
    document.querySelectorAll('[data-animate]').forEach(element => {
        observeElements.observe(element);
    });
}

// Counter animation function
function animateCounter(element) {
    const target = parseInt(element.dataset.target);
    const duration = 2000;
    const increment = target / (duration / 16);
    let current = 0;
    
    const updateCounter = () => {
        current += increment;
        if (current < target) {
            element.textContent = Math.floor(current);
            requestAnimationFrame(updateCounter);
        } else {
            element.textContent = target;
        }
    };
    
    updateCounter();
}

// Form validation and enhancement
function initializeFormValidation() {
    // Real-time validation for all forms
    document.querySelectorAll('form').forEach(form => {
        const inputs = form.querySelectorAll('input, textarea, select');
        
        inputs.forEach(input => {
            input.addEventListener('blur', function() {
                validateField(this);
            });
            
            input.addEventListener('input', function() {
                clearFieldError(this);
            });
        });
        
        // Enhanced form submission
        form.addEventListener('submit', function(e) {
            let isValid = true;
            
            inputs.forEach(input => {
                if (!validateField(input)) {
                    isValid = false;
                }
            });
            
            if (!isValid) {
                e.preventDefault();
                showNotification('Please fix the errors before submitting', 'error');
                
                // Focus on first invalid field
                const firstInvalid = form.querySelector('.is-invalid');
                if (firstInvalid) {
                    firstInvalid.focus();
                    firstInvalid.scrollIntoView({ behavior: 'smooth', block: 'center' });
                }
            } else {
                // Show loading state
                const submitBtn = form.querySelector('button[type="submit"]');
                if (submitBtn) {
                    showButtonLoading(submitBtn);
                }
            }
        });
    });
}

// Field validation function
function validateField(field) {
    const value = field.value.trim();
    const fieldType = field.type;
    const isRequired = field.hasAttribute('required');
    let isValid = true;
    let errorMessage = '';
    
    // Clear previous errors
    field.classList.remove('is-invalid');
    const existingError = field.parentElement.querySelector('.invalid-feedback');
    if (existingError) {
        existingError.remove();
    }
    
    // Required field validation
    if (isRequired && !value) {
        isValid = false;
        errorMessage = 'This field is required';
    }
    
    // Email validation
    else if (fieldType === 'email' && value) {
        const emailRegex = /^[^\s@]+@[^\s@]+\.[^\s@]+$/;
        if (!emailRegex.test(value)) {
            isValid = false;
            errorMessage = 'Please enter a valid email address';
        }
    }
    
    // Phone validation
    else if (fieldType === 'tel' && value) {
        const phoneRegex = /^[\+]?[1-9][\d]{0,15}$/;
        if (!phoneRegex.test(value.replace(/\s/g, ''))) {
            isValid = false;
            errorMessage = 'Please enter a valid phone number';
        }
    }
    
    // Password validation
    else if (fieldType === 'password' && value) {
        if (value.length < 8) {
            isValid = false;
            errorMessage = 'Password must be at least 8 characters long';
        }
    }
    
    // Number validation
    else if (fieldType === 'number' && value) {
        const min = field.getAttribute('min');
        const max = field.getAttribute('max');
        const numValue = parseFloat(value);
        
        if (min && numValue < parseFloat(min)) {
            isValid = false;
            errorMessage = `Value must be at least ${min}`;
        } else if (max && numValue > parseFloat(max)) {
            isValid = false;
            errorMessage = `Value must be no more than ${max}`;
        }
    }
    
    // Date validation
    else if (fieldType === 'date' && value) {
        const selectedDate = new Date(value);
        const today = new Date();
        today.setHours(0, 0, 0, 0);
        
        if (selectedDate <= today) {
            isValid = false;
            errorMessage = 'Please select a future date';
        }
    }
    
    if (!isValid) {
        field.classList.add('is-invalid');
        const errorDiv = document.createElement('div');
        errorDiv.className = 'invalid-feedback';
        errorDiv.textContent = errorMessage;
        field.parentElement.appendChild(errorDiv);
    }
    
    return isValid;
}

// Clear field error function
function clearFieldError(field) {
    field.classList.remove('is-invalid');
    const errorDiv = field.parentElement.querySelector('.invalid-feedback');
    if (errorDiv) {
        errorDiv.remove();
    }
}

// Image lazy loading
function initializeImageLazyLoading() {
    if ('IntersectionObserver' in window) {
        const imageObserver = new IntersectionObserver(function(entries) {
            entries.forEach(entry => {
                if (entry.isIntersecting) {
                    const img = entry.target;
                    img.src = img.dataset.src;
                    img.classList.remove('lazy');
                    img.classList.add('loaded');
                    imageObserver.unobserve(img);
                }
            });
        });
        
        document.querySelectorAll('img[data-src]').forEach(img => {
            imageObserver.observe(img);
        });
    }
}

// Search functionality
function initializeSearchFunctionality() {
    const searchInput = document.querySelector('#searchInput');
    const searchResults = document.querySelector('#searchResults');
    let searchTimeout;
    
    if (searchInput) {
        searchInput.addEventListener('input', function() {
            const query = this.value.trim();
            
            clearTimeout(searchTimeout);
            
            if (query.length < 2) {
                hideSearchResults();
                return;
            }
            
            searchTimeout = setTimeout(() => {
                performSearch(query);
            }, 300);
        });
        
        // Hide results when clicking outside
        document.addEventListener('click', function(e) {
            if (!searchInput.contains(e.target) && !searchResults.contains(e.target)) {
                hideSearchResults();
            }
        });
    }
}

// Perform search function
function performSearch(query) {
    const searchResults = document.querySelector('#searchResults');
    
    if (!searchResults) return;
    
    searchResults.innerHTML = '<div class="search-loading">Searching...</div>';
    searchResults.style.display = 'block';
    
    fetch(`/events/search/?q=${encodeURIComponent(query)}`)
        .then(response => response.json())
        .then(data => {
            displaySearchResults(data.results);
        })
        .catch(error => {
            console.error('Search error:', error);
            searchResults.innerHTML = '<div class="search-error">Search failed. Please try again.</div>';
        });
}

// Display search results
function displaySearchResults(results) {
    const searchResults = document.querySelector('#searchResults');
    
    if (!results || results.length === 0) {
        searchResults.innerHTML = '<div class="search-no-results">No events found</div>';
        return;
    }
    
    const html = results.map(result => `
        <div class="search-result-item" onclick="window.location.href='/event/${result.id}/'">
            <div class="search-result-content">
                ${result.image ? `<img src="${result.image}" alt="${result.name}" class="search-result-image">` : ''}
                <div class="search-result-details">
                    <h6>${result.name}</h6>
                    <small>${result.type} • ${result.location} • $${result.price}</small>
                </div>
            </div>
        </div>
    `).join('');
    
    searchResults.innerHTML = html;
}

// Hide search results
function hideSearchResults() {
    const searchResults = document.querySelector('#searchResults');
    if (searchResults) {
        searchResults.style.display = 'none';
    }
}

// Booking system enhancements
function initializeBookingSystem() {
    // Date picker enhancements
    const dateInputs = document.querySelectorAll('input[type="date"]');
    dateInputs.forEach(input => {
        // Set minimum date to tomorrow
        const tomorrow = new Date();
        tomorrow.setDate(tomorrow.getDate() + 1);
        input.min = tomorrow.toISOString().split('T')[0];
    });
    
    // Guest count calculator
    const guestInput = document.querySelector('#guest_count');
    const priceDisplay = document.querySelector('#total_price');
    
    if (guestInput && priceDisplay) {
        const basePrice = parseFloat(priceDisplay.dataset.basePrice || 0);
        
        guestInput.addEventListener('input', function() {
            const guests = parseInt(this.value) || 0;
            const totalPrice = basePrice * guests;
            priceDisplay.textContent = `${totalPrice.toFixed(2)}`;
            
            // Update price breakdown
            updatePriceBreakdown(guests, basePrice);
        });
    }
    
    // Booking form progress indicator
    const bookingForm = document.querySelector('#bookingForm');
    if (bookingForm) {
        const steps = bookingForm.querySelectorAll('.form-step');
        const progressBar = bookingForm.querySelector('.progress-bar');
        
        if (steps.length > 1 && progressBar) {
            initializeMultiStepForm(steps, progressBar);
        }
    }
}

// Multi-step form functionality
function initializeMultiStepForm(steps, progressBar) {
    let currentStep = 0;
    
    const nextButtons = document.querySelectorAll('.btn-next');
    const prevButtons = document.querySelectorAll('.btn-prev');
    
    nextButtons.forEach(btn => {
        btn.addEventListener('click', function() {
            if (validateCurrentStep(currentStep)) {
                currentStep++;
                showStep(currentStep);
                updateProgress();
            }
        });
    });
    
    prevButtons.forEach(btn => {
        btn.addEventListener('click', function() {
            currentStep--;
            showStep(currentStep);
            updateProgress();
        });
    });
    
    function showStep(stepIndex) {
        steps.forEach((step, index) => {
            step.style.display = index === stepIndex ? 'block' : 'none';
        });
    }
    
    function updateProgress() {
        const progress = ((currentStep + 1) / steps.length) * 100;
        progressBar.style.width = `${progress}%`;
    }
    
    function validateCurrentStep(stepIndex) {
        const currentStepElement = steps[stepIndex];
        const inputs = currentStepElement.querySelectorAll('input[required], select[required], textarea[required]');
        let isValid = true;
        
        inputs.forEach(input => {
            if (!validateField(input)) {
                isValid = false;
            }
        });
        
        return isValid;
    }
    
    // Initialize first step
    showStep(0);
    updateProgress();
}

// Price breakdown calculator
function updatePriceBreakdown(guests, basePrice) {
    const breakdown = document.querySelector('#price_breakdown');
    if (!breakdown) return;
    
    const subtotal = basePrice * guests;
    const tax = subtotal * 0.1; // 10% tax
    const total = subtotal + tax;
    
    breakdown.innerHTML = `
        <div class="price-row">
            <span>Base price (${guests} guests)</span>
            <span>${subtotal.toFixed(2)}</span>
        </div>
        <div class="price-row">
            <span>Tax (10%)</span>
            <span>${tax.toFixed(2)}</span>
        </div>
        <div class="price-row total">
            <span><strong>Total</strong></span>
            <span><strong>${total.toFixed(2)}</strong></span>
        </div>
    `;
}

// Gallery management for admin
function initializeGalleryManagement() {
    // Drag and drop functionality
    const uploadArea = document.querySelector('.upload-area');
    if (uploadArea) {
        ['dragenter', 'dragover', 'dragleave', 'drop'].forEach(eventName => {
            uploadArea.addEventListener(eventName, preventDefaults, false);
        });
        
        ['dragenter', 'dragover'].forEach(eventName => {
            uploadArea.addEventListener(eventName, highlight, false);
        });
        
        ['dragleave', 'drop'].forEach(eventName => {
            uploadArea.addEventListener(eventName, unhighlight, false);
        });
        
        uploadArea.addEventListener('drop', handleDrop, false);
        
        function preventDefaults(e) {
            e.preventDefault();
            e.stopPropagation();
        }
        
        function highlight() {
            uploadArea.classList.add('dragover');
        }
        
        function unhighlight() {
            uploadArea.classList.remove('dragover');
        }
        
        function handleDrop(e) {
            const dt = e.dataTransfer;
            const files = dt.files;
            handleFiles(files);
        }
    }
    
    // Image preview before upload
    const fileInput = document.querySelector('#galleryUpload');
    if (fileInput) {
        fileInput.addEventListener('change', function() {
            handleFiles(this.files);
        });
    }
    
    // Gallery filtering
    const filterButtons = document.querySelectorAll('.gallery-filter');
    filterButtons.forEach(button => {
        button.addEventListener('click', function() {
            const filter = this.dataset.filter;
            filterGalleryItems(filter);
            
            // Update active button
            filterButtons.forEach(btn => btn.classList.remove('active'));
            this.classList.add('active');
        });
    });
}

// Handle file uploads
function handleFiles(files) {
    const previewContainer = document.querySelector('#image_previews');
    if (!previewContainer) return;
    
    Array.from(files).forEach(file => {
        if (file.type.startsWith('image/')) {
            createImagePreview(file, previewContainer);
        }
    });
}

// Create image preview
function createImagePreview(file, container) {
    const reader = new FileReader();
    
    reader.onload = function(e) {
        const previewDiv = document.createElement('div');
        previewDiv.className = 'image-preview';
        previewDiv.innerHTML = `
            <img src="${e.target.result}" alt="Preview">
            <div class="preview-overlay">
                <button type="button" class="btn btn-sm btn-danger" onclick="removePreview(this)">
                    <i class="bi bi-trash"></i>
                </button>
            </div>
            <div class="preview-info">
                <small>${file.name}</small>
            </div>
        `;
        
        container.appendChild(previewDiv);
    };
    
    reader.readAsDataURL(file);
}

// Remove image preview
function removePreview(button) {
    const preview = button.closest('.image-preview');
    if (preview) {
        preview.remove();
    }
}

// Filter gallery items
function filterGalleryItems(filter) {
    const galleryItems = document.querySelectorAll('.gallery-item');
    
    galleryItems.forEach(item => {
        if (filter === 'all' || item.dataset.category === filter) {
            item.style.display = 'block';
            item.classList.add('fade-in');
        } else {
            item.style.display = 'none';
            item.classList.remove('fade-in');
        }
    });
}

// Notification system
function initializeNotifications() {
    // Auto-dismiss alerts
    document.querySelectorAll('.alert').forEach(alert => {
        if (alert.classList.contains('alert-success')) {
            setTimeout(() => {
                dismissAlert(alert);
            }, 5000);
        }
    });
    
    // Toast notifications for AJAX actions
    window.showNotification = function(message, type = 'info', duration = 5000) {
        const toastContainer = getOrCreateToastContainer();
        const toast = createToast(message, type);
        
        toastContainer.appendChild(toast);
        
        // Trigger animation
        setTimeout(() => toast.classList.add('show'), 100);
        
        // Auto dismiss
        setTimeout(() => {
            dismissToast(toast);
        }, duration);
    };
}

// Create toast container
function getOrCreateToastContainer() {
    let container = document.querySelector('#toast-container');
    if (!container) {
        container = document.createElement('div');
        container.id = 'toast-container';
        container.className = 'toast-container position-fixed top-0 end-0 p-3';
        container.style.zIndex = '9999';
        document.body.appendChild(container);
    }
    return container;
}

// Create toast element
function createToast(message, type) {
    const toast = document.createElement('div');
    toast.className = `toast align-items-center text-white bg-${type === 'error' ? 'danger' : type} border-0`;
    toast.setAttribute('role', 'alert');
    
    toast.innerHTML = `
        <div class="d-flex">
            <div class="toast-body">
                <i class="bi bi-${getIconForType(type)} me-2"></i>
                ${message}
            </div>
            <button type="button" class="btn-close btn-close-white me-2 m-auto" onclick="dismissToast(this.closest('.toast'))"></button>
        </div>
    `;
    
    return toast;
}

// Get icon for notification type
function getIconForType(type) {
    const icons = {
        success: 'check-circle',
        error: 'exclamation-triangle',
        warning: 'exclamation-circle',
        info: 'info-circle'
    };
    return icons[type] || 'info-circle';
}

// Dismiss toast
function dismissToast(toast) {
    toast.classList.remove('show');
    setTimeout(() => {
        if (toast.parentNode) {
            toast.parentNode.removeChild(toast);
        }
    }, 300);
}

// Dismiss alert
function dismissAlert(alert) {
    alert.style.opacity = '0';
    setTimeout(() => {
        if (alert.parentNode) {
            alert.parentNode.removeChild(alert);
        }
    }, 300);
}

// Button loading state
function showButtonLoading(button) {
    const originalText = button.innerHTML;
    button.dataset.originalText = originalText;
    button.innerHTML = '<i class="bi bi-hourglass-split me-2"></i>Loading...';
    button.disabled = true;
    
    // Auto-restore after 10 seconds (fallback)
    setTimeout(() => {
        restoreButton(button);
    }, 10000);
}

// Restore button state
function restoreButton(button) {
    if (button.dataset.originalText) {
        button.innerHTML = button.dataset.originalText;
        button.disabled = false;
        delete button.dataset.originalText;
    }
}

// Performance optimizations
function initializePerformanceOptimizations() {
    // Throttle scroll events
    let scrollTimeout;
    const originalScrollHandler = window.onscroll;
    
    window.onscroll = function() {
        if (scrollTimeout) {
            cancelAnimationFrame(scrollTimeout);
        }
        
        scrollTimeout = requestAnimationFrame(function() {
            if (originalScrollHandler) {
                originalScrollHandler();
            }
        });
    };
    
    // Preload critical images
    const criticalImages = document.querySelectorAll('[data-preload]');
    criticalImages.forEach(img => {
        const link = document.createElement('link');
        link.rel = 'preload';
        link.as = 'image';
        link.href = img.src || img.dataset.src;
        document.head.appendChild(link);
    });
    
    // Optimize animations for low-end devices
    if (navigator.hardwareConcurrency && navigator.hardwareConcurrency <= 2) {
        document.body.classList.add('reduced-animations');
    }
    
    // Memory cleanup for large pages
    window.addEventListener('beforeunload', function() {
        // Clean up event listeners and intervals
        clearAllIntervals();
        removeEventListeners();
    });
}

// Mobile-specific optimizations
function initializeMobileOptimizations() {
    // Touch-friendly interactions
    document.body.classList.add('touch-device');
    
    // Prevent zoom on form inputs
    const viewportMeta = document.querySelector('meta[name="viewport"]');
    if (viewportMeta) {
        viewportMeta.content = 'width=device-width, initial-scale=1.0, maximum-scale=1.0, user-scalable=no';
    }
    
    // Optimize touch scrolling
    document.body.style.webkitOverflowScrolling = 'touch';
    
    // Mobile menu optimizations
    const mobileMenu = document.querySelector('.navbar-collapse');
    if (mobileMenu) {
        // Close menu when scrolling
        let scrollTimer;
        window.addEventListener('scroll', function() {
            if (mobileMenu.classList.contains('show')) {
                clearTimeout(scrollTimer);
                scrollTimer = setTimeout(() => {
                    if (window.scrollY > 100) {
                        const toggler = document.querySelector('.navbar-toggler');
                        if (toggler) toggler.click();
                    }
                }, 150);
            }
        }, { passive: true });
    }
    
    // Optimize images for mobile
    const images = document.querySelectorAll('img');
    images.forEach(img => {
        if (img.dataset.mobileSrc) {
            img.src = img.dataset.mobileSrc;
        }
    });
    
    // Swipe gestures for galleries
    initializeSwipeGestures();
}

// Initialize swipe gestures
function initializeSwipeGestures() {
    const galleries = document.querySelectorAll('.gallery-container');
    
    galleries.forEach(gallery => {
        let startX, startY, distX, distY;
        const threshold = 50; // minimum distance for swipe
        
        gallery.addEventListener('touchstart', function(e) {
            startX = e.touches[0].clientX;
            startY = e.touches[0].clientY;
        }, { passive: true });
        
        gallery.addEventListener('touchend', function(e) {
            distX = e.changedTouches[0].clientX - startX;
            distY = e.changedTouches[0].clientY - startY;
            
            if (Math.abs(distX) > Math.abs(distY) && Math.abs(distX) > threshold) {
                if (distX > 0) {
                    // Swipe right
                    navigateGallery(gallery, 'prev');
                } else {
                    // Swipe left
                    navigateGallery(gallery, 'next');
                }
            }
        }, { passive: true });
    });
}

// Navigate gallery
function navigateGallery(gallery, direction) {
    const items = gallery.querySelectorAll('.gallery-item');
    const activeItem = gallery.querySelector('.gallery-item.active');
    let currentIndex = Array.from(items).indexOf(activeItem);
    
    if (direction === 'next') {
        currentIndex = (currentIndex + 1) % items.length;
    } else {
        currentIndex = (currentIndex - 1 + items.length) % items.length;
    }
    
    items.forEach((item, index) => {
        item.classList.toggle('active', index === currentIndex);
    });
}

// Utility functions
function debounce(func, wait) {
    let timeout;
    return function executedFunction(...args) {
        const later = () => {
            clearTimeout(timeout);
            func(...args);
        };
        clearTimeout(timeout);
        timeout = setTimeout(later, wait);
    };
}

function throttle(func, limit) {
    let inThrottle;
    return function() {
        const args = arguments;
        const context = this;
        if (!inThrottle) {
            func.apply(context, args);
            inThrottle = true;
            setTimeout(() => inThrottle = false, limit);
        }
    };
}

function clearAllIntervals() {
    const highestId = setTimeout(() => {}, 0);
    for (let i = 0; i < highestId; i++) {
        clearTimeout(i);
        clearInterval(i);
    }
}

function removeEventListeners() {
    // Remove major event listeners to prevent memory leaks
    window.onscroll = null;
    window.onresize = null;
    document.onclick = null;
}

// Export functions for global use
window.EventSphere = {
    showNotification,
    showButtonLoading,
    restoreButton,
    validateField,
    clearFieldError,
    debounce,
    throttle
};

// Service Worker registration for PWA capabilities
if ('serviceWorker' in navigator) {
    window.addEventListener('load', function() {
        navigator.serviceWorker.register('/sw.js')
            .then(function(registration) {
                console.log('SW registered: ', registration);
            })
            .catch(function(registrationError) {
                console.log('SW registration failed: ', registrationError);
            });
    });
}