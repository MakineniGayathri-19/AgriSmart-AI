// main.js — Home page interactions

function toggleNavigation() {
  const links = document.getElementById('nav-links');
  const button = document.querySelector('.nav-toggle');
  if (!links || !button) return;
  const open = links.classList.toggle('open');
  button.setAttribute('aria-expanded', String(open));
}

// Smooth scroll for anchor links
document.querySelectorAll('a[href^="#"]').forEach(a => {
  a.addEventListener('click', e => {
    const target = document.querySelector(a.getAttribute('href'));
    if (target) { e.preventDefault(); target.scrollIntoView({ behavior: 'smooth' }); }
  });
});

// Animate stats on scroll
const observer = new IntersectionObserver(entries => {
  entries.forEach(entry => {
    if (entry.isIntersecting) {
      entry.target.querySelectorAll('.stat-num').forEach(el => {
        const target = parseFloat(el.textContent.replace('%',''));
        const isPercent = el.textContent.includes('%');
        let start = 0;
        const step = () => {
          start += target / 40;
          el.textContent = (start >= target ? target : Math.floor(start)) + (isPercent ? '%' : '');
          if (start < target) requestAnimationFrame(step);
        };
        step();
      });
      observer.unobserve(entry.target);
    }
  });
});
const statsBar = document.querySelector('.stats-bar');
if (statsBar) observer.observe(statsBar);
