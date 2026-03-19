document.addEventListener('DOMContentLoaded', () => {
    // Check local storage for saved theme
    const savedTheme = localStorage.getItem('tokenSystemTheme') || 'default';
    const htmlElement = document.documentElement;
    
    // Apply saved theme on load
    setTheme(savedTheme);

    // Add click listeners to theme buttons
    const themeButtons = document.querySelectorAll('.theme-btn');
    themeButtons.forEach(btn => {
        btn.addEventListener('click', () => {
            const theme = btn.getAttribute('data-set-theme');
            setTheme(theme);
        });
    });

    function setTheme(theme) {
        // Set the data attribute
        htmlElement.setAttribute('data-theme', theme);
        // Save to local storage
        localStorage.setItem('tokenSystemTheme', theme);
        
        // Update active state on buttons
        themeButtons.forEach(btn => {
            if (btn.getAttribute('data-set-theme') === theme) {
                btn.classList.add('active');
            } else {
                btn.classList.remove('active');
            }
        });
    }

    // Optional: Add simple animation to numbers on load
    const statValues = document.querySelectorAll('.stat-value');
    statValues.forEach(stat => {
        const finalValue = parseInt(stat.innerText, 10);
        if(!isNaN(finalValue) && finalValue > 0) {
            animateValue(stat, 0, finalValue, 1000);
        }
    });

    function animateValue(obj, start, end, duration) {
        let startTimestamp = null;
        const step = (timestamp) => {
            if (!startTimestamp) startTimestamp = timestamp;
            const progress = Math.min((timestamp - startTimestamp) / duration, 1);
            obj.innerHTML = Math.floor(progress * (end - start) + start);
            if (progress < 1) {
                window.requestAnimationFrame(step);
            }
        };
        window.requestAnimationFrame(step);
    }
});
