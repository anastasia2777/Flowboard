document.addEventListener('DOMContentLoaded', () => {
    const msgs = document.querySelectorAll('.messages .alert');
    msgs.forEach(el => {
         setTimeout(() => {
             el.style.transition = 'opacity 0.1s';
             el.style.opacity = '0';
             setTimeout(() => el.remove(), 200);
         }, 2500);
    });
});