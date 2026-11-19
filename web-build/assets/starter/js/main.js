/* สคริปต์พื้นฐานของเว็บ — ไม่ใช้ไลบรารีภายนอก
   1. เมนูมือถือ  2. เงาใต้แถบเมนู  3. เนื้อหาค่อย ๆ ปรากฏตอนเลื่อน
   4. ปีปัจจุบันในท้ายเว็บ  5. ฟอร์มตัวอย่าง */
(function () {
  'use strict';

  var root = document.documentElement;

  /* 1. เมนูมือถือ ------------------------------------------------------- */
  var toggle = document.querySelector('[data-nav-toggle]');
  var nav = document.querySelector('[data-nav]');

  if (toggle && nav) {
    var toggleLabel = toggle.querySelector('.sr-only');

    var setOpen = function (open) {
      nav.classList.toggle('is-open', open);
      toggle.setAttribute('aria-expanded', String(open));
      if (toggleLabel) toggleLabel.textContent = open ? 'ปิดเมนู' : 'เปิดเมนู';
    };

    toggle.addEventListener('click', function () {
      setOpen(!nav.classList.contains('is-open'));
    });

    // กดลิงก์ในเมนูแล้วปิดเมนู
    nav.addEventListener('click', function (event) {
      if (event.target.closest('a')) setOpen(false);
    });

    // กด Esc เพื่อปิด
    document.addEventListener('keydown', function (event) {
      if (event.key === 'Escape' && nav.classList.contains('is-open')) {
        setOpen(false);
        toggle.focus();
      }
    });
  }

  /* 2. เงาใต้แถบเมนูเมื่อเลื่อนลง ---------------------------------------- */
  var header = document.querySelector('[data-header]');

  if (header) {
    var onScroll = function () {
      header.classList.toggle('is-scrolled', window.scrollY > 8);
    };
    onScroll();
    window.addEventListener('scroll', onScroll, { passive: true });
  }

  /* 3. เนื้อหาค่อย ๆ ปรากฏตอนเลื่อนถึง ------------------------------------ */
  var revealItems = Array.prototype.slice.call(document.querySelectorAll('[data-reveal]'));
  var prefersReducedMotion = window.matchMedia('(prefers-reduced-motion: reduce)').matches;

  if (revealItems.length && 'IntersectionObserver' in window && !prefersReducedMotion) {
    // สิ่งที่อยู่ในจออยู่แล้วให้แสดงทันที จะได้ไม่กระพริบตอนโหลดหน้า
    revealItems.forEach(function (el) {
      if (el.getBoundingClientRect().top < window.innerHeight) el.classList.add('is-visible');
    });
    root.classList.add('reveal-ready');

    var observer = new IntersectionObserver(function (entries) {
      entries.forEach(function (entry) {
        if (entry.isIntersecting) {
          entry.target.classList.add('is-visible');
          observer.unobserve(entry.target);
        }
      });
    }, { rootMargin: '0px 0px -10% 0px' });

    revealItems.forEach(function (el) {
      if (!el.classList.contains('is-visible')) observer.observe(el);
    });
  }

  /* 4. ปีปัจจุบันในท้ายเว็บ ---------------------------------------------- */
  var year = document.querySelector('[data-year]');
  if (year) year.textContent = String(new Date().getFullYear());

  /* 5. ฟอร์มตัวอย่าง -----------------------------------------------------
     ฟอร์มที่มี data-demo ยังไม่ได้ต่อกับระบบรับข้อความ จึงบอกผู้ใช้ตรง ๆ
     แทนที่จะเงียบหรือทำเหมือนส่งสำเร็จ เมื่อต่อระบบจริงแล้วให้ลบ data-demo ออก */
  var demoForm = document.querySelector('form[data-demo]');

  if (demoForm) {
    demoForm.addEventListener('submit', function (event) {
      event.preventDefault();
      var status = demoForm.querySelector('[data-form-status]');
      if (status) {
        status.dataset.state = 'error';
        status.textContent = 'ฟอร์มนี้ยังไม่ได้เชื่อมต่อระบบรับข้อความ กรุณาติดต่อผ่านช่องทางด้านข้าง';
      }
    });
  }
})();
