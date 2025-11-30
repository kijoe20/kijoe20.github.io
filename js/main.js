/**
 * Main initialization function - runs when DOM is fully loaded
 * Initializes all website features and functionality
 */
document.addEventListener("DOMContentLoaded", function () {
  // Update copyright year dynamically
  const yearElement = document.getElementById("current-year");
  if (yearElement) {
    yearElement.innerText = new Date().getFullYear();
  }

  // Initialize smooth scroll for anchor links
  initSmoothScroll();

  // Add scroll animation for elements
  initScrollAnimations();

  // Enable sticky header
  initStickyHeader();

  // Initialize mobile navigation
  initMobileNav();
});

/**
 * Initialize smooth scrolling for anchor links
 * Handles navigation links and footer links with smooth scroll behavior
 */
function initSmoothScroll() {
  // Get all anchor links except those in the mobile navigation menu
  // This prevents conflicts with the special mobile navigation handling
  const anchors = Array.from(document.querySelectorAll('a[href^="#"]')).filter(
    (link) => !link.closest(".main-nav")
  );

  anchors.forEach((anchor) => {
    anchor.addEventListener("click", function (e) {
      e.preventDefault();

      const targetId = this.getAttribute("href");
      const targetElement = document.querySelector(targetId);

      if (targetElement) {
        // Scroll to target with offset for sticky header
        window.scrollTo({
          top: targetElement.offsetTop - 80,
          behavior: "smooth",
        });
      }
    });
  });

  // Footer links should work the same way as well
  const footerLinks = document.querySelectorAll('.footer-links a[href^="#"]');
  if (footerLinks.length > 0) {
    footerLinks.forEach((link) => {
      link.addEventListener("click", function (e) {
        e.preventDefault();

        const targetId = this.getAttribute("href");
        const targetElement = document.querySelector(targetId);

        if (targetElement) {
          window.scrollTo({
            top: targetElement.offsetTop - 80,
            behavior: "smooth",
          });
        }
      });
    });
  }
}

/**
 * Initialize scroll animations for elements
 * Adds fade-in animation to sections as they come into viewport
 */
function initScrollAnimations() {
  const sections = document.querySelectorAll("section");

  if (sections.length === 0) return;

  // Function to check if element is in viewport (80% threshold)
  const isInViewport = function (element) {
    const rect = element.getBoundingClientRect();
    return (
      rect.top <=
      (window.innerHeight || document.documentElement.clientHeight) * 0.8
    );
  };

  // Add fade-in class to visible sections
  const handleScroll = function () {
    sections.forEach((section) => {
      if (isInViewport(section) && !section.classList.contains("appear")) {
        section.classList.add("appear");
      }
    });
  };

  // Add scroll event listener and check on initial load
  window.addEventListener("scroll", handleScroll);
  handleScroll(); // Check on initial load

  // Dynamically add CSS for animation (only if not already present)
  if (!document.getElementById("scroll-animation-style")) {
    const style = document.createElement("style");
    style.id = "scroll-animation-style";
    style.textContent = `
      section {
        opacity: 0;
        transform: translateY(20px);
        transition: opacity 0.6s ease, transform 0.6s ease;
      }
      section.appear {
        opacity: 1;
        transform: translateY(0);
      }
    `;
    document.head.appendChild(style);
  }
}

/**
 * Initialize a sticky header on scroll
 * Makes the header stick to the top when scrolling down
 */
function initStickyHeader() {
  const header = document.querySelector("header");
  const mainContent = document.querySelector("main");

  // Skip if no header/main or if it's the simple header (handled by CSS)
  if (!header || !mainContent || header.classList.contains("simple-header")) return;

  const headerHeight = header.offsetHeight;
  let isSticky = false;

  window.addEventListener("scroll", function () {
    if (window.scrollY > headerHeight / 2 && !isSticky) {
      // Becoming sticky - add class and adjust main content padding
      header.classList.add("sticky");
      mainContent.style.paddingTop = headerHeight + "px";
      isSticky = true;
    } else if (window.scrollY <= headerHeight / 2 && isSticky) {
      // Removing sticky - remove class and reset padding
      header.classList.remove("sticky");
      mainContent.style.paddingTop = "0px";
      isSticky = false;
    }
  });

  // Handle initial state on page load (in case page is loaded mid-scroll)
  if (window.scrollY > headerHeight / 2) {
    header.classList.add("sticky");
    mainContent.style.paddingTop = headerHeight + "px";
    isSticky = true;
  }
}

/**
 * Initialize mobile navigation
 * Handles mobile menu toggle, open/close functionality, and link clicks
 */
function initMobileNav() {
  const mobileNavToggle = document.querySelector(".mobile-nav-toggle");
  const mainNav = document.querySelector(".main-nav");
  const body = document.body;
  const navLinks = document.querySelectorAll(".main-nav a");

  // Exit early if mobile nav toggle doesn't exist (desktop-only pages)
  if (!mobileNavToggle || !mainNav) return;

  // Ensure menu is hidden on page load
  mainNav.classList.remove("show");

  // Toggle navigation when the button is clicked
  mobileNavToggle.addEventListener("click", function (e) {
    e.preventDefault();
    e.stopPropagation();

    // Force visibility before toggling class to ensure transitions work
    if (!mainNav.classList.contains("show")) {
      mainNav.style.visibility = "visible";
    }

    mainNav.classList.toggle("show");
    body.classList.toggle("nav-open");

    // Change the icon based on state (hamburger ↔ X)
    const icon = this.querySelector("i");
    if (icon) {
      if (mainNav.classList.contains("show")) {
        icon.classList.remove("fa-bars");
        icon.classList.add("fa-times");
      } else {
        icon.classList.remove("fa-times");
        icon.classList.add("fa-bars");

        // Add a small delay before hiding the menu completely
        setTimeout(() => {
          if (!mainNav.classList.contains("show")) {
            mainNav.style.visibility = "";
          }
        }, 300); // Match this with the CSS transition time
      }
    }
  });

  // Helper function for closing the navigation
  const closeNavigation = function () {
    mainNav.classList.remove("show");
    body.classList.remove("nav-open");

    const icon = mobileNavToggle.querySelector("i");
    if (icon) {
      icon.classList.remove("fa-times");
      icon.classList.add("fa-bars");
    }

    // Add a small delay before hiding the menu completely
    setTimeout(() => {
      if (!mainNav.classList.contains("show")) {
        mainNav.style.visibility = "";
      }
    }, 300); // Match this with the CSS transition time
  };

  // Close navigation when a link is clicked (mobile only)
  if (navLinks.length > 0) {
    navLinks.forEach((link) => {
      // Remove any existing click handlers to prevent duplicates
      link.removeEventListener("click", navLinkHandler);

      // Add the click handler
      link.addEventListener("click", navLinkHandler);
    });
  }

  // Handler function for navigation links
  function navLinkHandler(e) {
    // Only handle mobile navigation (screen width <= 768px)
    if (window.innerWidth <= 768) {
      // Prevent the default scroll behavior
      e.preventDefault();
      e.stopPropagation();

      // Get the target section
      const targetId = this.getAttribute("href");
      const targetElement = document.querySelector(targetId);

      if (!targetElement) {
        // Silently fail if target doesn't exist
        closeNavigation();
        return;
      }

      // Close the menu first with a very short delay
      setTimeout(() => {
        closeNavigation();

        // Then scroll to the section after the menu starts closing
        setTimeout(() => {
          window.scrollTo({
            top: targetElement.offsetTop - 80,
            behavior: "smooth",
          });
        }, 300);
      }, 50);
    }
  }

  // Close navigation when clicking outside
  document.addEventListener("click", function (e) {
    if (
      window.innerWidth <= 768 &&
      mainNav.classList.contains("show") &&
      !mainNav.contains(e.target) &&
      !mobileNavToggle.contains(e.target)
    ) {
      closeNavigation();
    }
  });
}
