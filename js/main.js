// Общая логика для всех страниц
(function () {
  // Подсветка активного пункта меню
  const page = location.pathname.split("/").pop() || "index.html";
  document.querySelectorAll(".nav a").forEach((a) => {
    if (a.getAttribute("href") === page) a.classList.add("active");
  });

  // Мобильное меню
  const burger = document.querySelector(".burger");
  const nav = document.querySelector(".nav");
  if (burger && nav) {
    burger.addEventListener("click", () => {
      const open = nav.classList.toggle("open");
      burger.setAttribute("aria-expanded", String(open));
    });
  }

  // Плавное появление блоков
  const els = document.querySelectorAll(".reveal");
  if ("IntersectionObserver" in window) {
    const io = new IntersectionObserver(
      (entries) =>
        entries.forEach((e) => {
          if (e.isIntersecting) {
            e.target.classList.add("in");
            io.unobserve(e.target);
          }
        }),
      { threshold: 0.12 }
    );
    els.forEach((el) => io.observe(el));
  } else {
    els.forEach((el) => el.classList.add("in"));
  }

  // Фильтр проектов
  const filters = document.querySelectorAll(".filter");
  const projects = document.querySelectorAll(".project");
  filters.forEach((btn) =>
    btn.addEventListener("click", () => {
      filters.forEach((b) => b.classList.remove("active"));
      btn.classList.add("active");
      const f = btn.dataset.filter;
      projects.forEach((p) => {
        p.hidden = f !== "all" && !p.dataset.tags.split(" ").includes(f);
      });
    })
  );

  // Копирование контактов
  document.querySelectorAll(".copy").forEach((btn) =>
    btn.addEventListener("click", async (e) => {
      e.preventDefault();
      try {
        await navigator.clipboard.writeText(btn.dataset.copy);
        const t = btn.textContent;
        btn.textContent = "скопировано";
        setTimeout(() => (btn.textContent = t), 1400);
      } catch (_) {}
    })
  );

  // Форма: собирает письмо и открывает почтовый клиент (без бэкенда)
  const form = document.querySelector("#contact-form");
  if (form) {
    // Предвыбор формата из ссылки (?type=audit|project|team)
    const key = new URLSearchParams(location.search).get("type");
    const opt = key && form.querySelector(`option[data-key="${key}"]`);
    if (opt) opt.selected = true;

    const startedAt = Date.now();
    const status = document.querySelector("#form-status");
    const btn = document.querySelector("#submit-btn");

    const mailtoFallback = (d) => {
      const subject = `Запрос с сайта: ${d.get("type")}`;
      const body =
        `Имя: ${d.get("name")}\n` +
        `Контакт: ${d.get("contact")}\n` +
        `Формат: ${d.get("type")}\n\n` +
        `${d.get("message")}`;
      location.href =
        "mailto:roucke@mail.ru?subject=" + encodeURIComponent(subject) + "&body=" + encodeURIComponent(body);
    };
    const setStatus = (text, kind) => {
      status.textContent = text;
      status.className = "form-status " + (kind || "muted");
    };

    form.addEventListener("submit", async (e) => {
      e.preventDefault();
      const d = new FormData(form);
      const payload = Object.fromEntries(d.entries());
      payload.started_at = startedAt;
      btn.disabled = true;
      setStatus("Отправляю…");
      try {
        const r = await fetch("/api/lead", {
          method: "POST",
          headers: { "Content-Type": "application/json" },
          body: JSON.stringify(payload),
        });
        const res = await r.json().catch(() => ({}));
        if (r.ok && res.ok) {
          form.reset();
          setStatus("Спасибо! Заявка у меня, отвечу в течение дня.", "ok");
        } else if (r.status === 422) {
          setStatus("Проверьте поля: " + (res.error || "ошибка в форме"), "err");
        } else {
          throw new Error(res.error || r.status);
        }
      } catch (err) {
        // функция недоступна (локальный просмотр, сбой Telegram) — открываем почту
        setStatus("Не получилось отправить напрямую — открываю почту с готовым письмом.", "err");
        mailtoFallback(d);
      } finally {
        btn.disabled = false;
      }
    });
  }

  // Год в футере
  const y = document.querySelector("#year");
  if (y) y.textContent = new Date().getFullYear();
})();
