/**
 * Premium Portfolio - Main JavaScript
 * Lightweight, performant, and accessible
 */

(function() {
    'use strict';

    // ========================================================================
    // Navigation
    // ========================================================================

    const navbar = document.querySelector('.navbar');
    const navbarToggle = document.querySelector('.navbar-toggle');
    const navbarMobile = document.querySelector('.navbar-mobile');

    // Mobile menu toggle
    if (navbarToggle && navbarMobile) {
        navbarToggle.addEventListener('click', function() {
            const expanded = this.getAttribute('aria-expanded') === 'true' ? false : true;
            this.setAttribute('aria-expanded', expanded);
            navbarMobile.setAttribute('aria-hidden', !expanded);
            document.body.style.overflow = expanded ? 'hidden' : '';
        });
    }

    // Close mobile menu on link click
    document.querySelectorAll('.navbar-mobile-links a').forEach(link => {
        link.addEventListener('click', function() {
            if (navbarToggle && navbarMobile) {
                navbarToggle.setAttribute('aria-expanded', 'false');
                navbarMobile.setAttribute('aria-hidden', 'true');
                document.body.style.overflow = '';
            }
        });
    });

    // Navbar scroll effect
    let lastScroll = 0;
    window.addEventListener('scroll', function() {
        const currentScroll = window.pageYOffset;

        if (currentScroll > 50) {
            navbar.classList.add('scrolled');
        } else {
            navbar.classList.remove('scrolled');
        }

        lastScroll = currentScroll;
    }, { passive: true });

    // ========================================================================
    // Flash Messages Auto-Dismiss
    // ========================================================================

    document.querySelectorAll('.flash-message').forEach(message => {
        const closeBtn = message.querySelector('.flash-close');
        if (closeBtn) {
            closeBtn.addEventListener('click', function() {
                message.style.opacity = '0';
                setTimeout(() => {
                    message.remove();
                }, 300);
            });
        }

        // Auto-dismiss after 5 seconds
        setTimeout(() => {
            if (message.parentNode) {
                message.style.opacity = '0';
                setTimeout(() => {
                    if (message.parentNode) {
                        message.remove();
                    }
                }, 300);
            }
        }, 5000);
    });

    // ========================================================================
    // Smooth Scroll for Anchor Links
    // ========================================================================

    document.querySelectorAll('a[href^="#"]').forEach(anchor => {
        anchor.addEventListener('click', function(e) {
            const targetId = this.getAttribute('href');
            if (targetId === '#') return;

            const target = document.querySelector(targetId);
            if (target) {
                e.preventDefault();
                const navHeight = navbar ? navbar.offsetHeight : 0;
                const targetPosition = target.getBoundingClientRect().top + window.pageYOffset - navHeight;

                window.scrollTo({
                    top: targetPosition,
                    behavior: 'smooth'
                });
            }
        });
    });

    // ========================================================================
    // Image Lazy Loading
    // ========================================================================

    if ('IntersectionObserver' in window) {
        const lazyImages = document.querySelectorAll('img[loading="lazy"]');

        const imageObserver = new IntersectionObserver((entries, observer) => {
            entries.forEach(entry => {
                if (entry.isIntersecting) {
                    const img = entry.target;
                    img.src = img.src; // Trigger load
                    observer.unobserve(img);
                }
            });
        });

        lazyImages.forEach(img => {
            imageObserver.observe(img);
        });
    }

    // ========================================================================
    // Skill Bar Animation
    // ========================================================================

    if ('IntersectionObserver' in window) {
        const skillBars = document.querySelectorAll('.skill-bar-fill');

        const barObserver = new IntersectionObserver((entries, observer) => {
            entries.forEach(entry => {
                if (entry.isIntersecting) {
                    const bar = entry.target;
                    const width = bar.style.width;
                    bar.style.width = '0%';

                    setTimeout(() => {
                        bar.style.width = width;
                    }, 200);

                    observer.unobserve(bar);
                }
            });
        }, { threshold: 0.3 });

        skillBars.forEach(bar => {
            barObserver.observe(bar);
        });
    }

    // ========================================================================
    // Form Validation
    // ========================================================================

    document.querySelectorAll('form[novalidate]').forEach(form => {
        form.addEventListener('submit', function(e) {
            let isValid = true;
            const errors = {};

            // Validate required fields
            this.querySelectorAll('[required]').forEach(field => {
                if (!field.value.trim()) {
                    const fieldName = field.getAttribute('name') || 'field';
                    errors[fieldName] = 'This field is required';
                    field.classList.add('error');
                    isValid = false;
                } else {
                    field.classList.remove('error');
                }
            });

            // Validate email
            const emailField = this.querySelector('input[type="email"]');
            if (emailField && emailField.value.trim()) {
                const emailRegex = /^[^\s@]+@[^\s@]+\.[^\s@]+$/;
                if (!emailRegex.test(emailField.value.trim())) {
                    errors.email = 'Please enter a valid email address';
                    emailField.classList.add('error');
                    isValid = false;
                }
            }

            if (!isValid) {
                e.preventDefault();
                // Show error messages
                for (const [field, message] of Object.entries(errors)) {
                    const errorElement = document.getElementById(`${field}-error`);
                    if (errorElement) {
                        errorElement.textContent = message;
                    }
                }
            }
        });
    });

    // ========================================================================
    // Keyboard Navigation for Dropdowns/Menus
    // ========================================================================

    document.querySelectorAll('[role="menubar"]').forEach(menu => {
        const items = menu.querySelectorAll('[role="menuitem"]');

        menu.addEventListener('keydown', function(e) {
            const currentItem = document.activeElement;
            if (!currentItem || !currentItem.closest('[role="menubar"]')) return;

            const currentIndex = Array.from(items).indexOf(currentItem);
            let newIndex = currentIndex;

            if (e.key === 'ArrowRight' || e.key === 'ArrowDown') {
                e.preventDefault();
                newIndex = (currentIndex + 1) % items.length;
            } else if (e.key === 'ArrowLeft' || e.key === 'ArrowUp') {
                e.preventDefault();
                newIndex = (currentIndex - 1 + items.length) % items.length;
            }

            if (newIndex !== currentIndex) {
                items[newIndex].focus();
            }
        });
    });

    // ========================================================================
    // Console Warning for Development
    // ========================================================================

    console.log('%c🚀 Portfolio Application', 'font-size: 20px; font-weight: bold; color: #4f8cff;');
    console.log('%cBuilt with Flask · Premium Portfolio UI', 'font-size: 12px; color: #6b6b6b;');
    console.log('%c© ' + new Date().getFullYear() + ' All rights reserved.', 'font-size: 12px; color: #6b6b6b;');

})();