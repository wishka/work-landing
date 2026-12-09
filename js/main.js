// Общая логика для всех страниц и языков (язык берётся из <html lang>)
(function () {
  "use strict";

  const LANG = (document.documentElement.lang || "ru").slice(0, 2);
  const EMAIL = "roucke013@gmail.com";

  const T = {
    ru: {
      copied: "скопировано",
      sending: "Отправляю…",
      sent: "Спасибо! Заявка у меня, отвечу в течение дня.",
      invalid: "Проверьте, что заполнены имя, контакт и описание задачи.",
      fallback: "Не получилось отправить напрямую — открываю почту с готовым письмом.",
      subject: "Запрос с сайта",
      fields: ["Имя", "Контакт", "Формат"],
    },
    en: {
      copied: "copied",
      sending: "Sending…",
      sent: "Thank you! I've got your request and will reply within a day.",
      invalid: "Please fill in your name, contact and a short description of the task.",
      fallback: "Couldn't send it directly — opening your email client with a ready message.",
      subject: "Website enquiry",
      fields: ["Name", "Contact", "Format"],
    },
    ja: {
      copied: "コピーしました",
      sending: "送信中…",
      sent: "ありがとうございます。内容を確認し、1営業日以内にご連絡します。",
      invalid: "お名前・連絡先・ご相談内容をご入力ください。",
      fallback: "直接送信できなかったため、メールアプリを開きます。",
      subject: "ウェブサイトからのお問い合わせ",
      fields: ["お名前", "連絡先", "ご相談の種類"],
    },
  }[LANG] || null;
  const t = T || {};

  const store = {
    get(k) { try { return localStorage.getItem(k); } catch (_) { return null; } },
    set(k, v) { try { localStorage.setItem(k, v); } catch (_) {} },
  };

  // Мобильное меню
  const burger = document.querySelector(".burger");
  const nav = document.querySelector(".nav");
  if (burger && nav) {
    burger.addEventListener("click", () => {
      const open = nav.classList.toggle("open");
      burger.setAttribute("aria-expanded", String(open));
    });
  }

  // Переключатель языка: запоминаем выбор
  document.querySelectorAll(".lang-switch a").forEach((a) =>
    a.addEventListener("click", () => store.set("lang", a.dataset.lang))
  );

  // Подсказка о языке — без автоматических редиректов (они мешают поисковикам).
  // Показываем один раз, если браузер на en/ja, а человек открыл другую версию и сам язык не выбирал.
  (function langHint() {
    if (store.get("lang") || store.get("lang-hint-closed")) return;
    const want = (navigator.languages || [navigator.language || ""])
      .map((l) => String(l).slice(0, 2).toLowerCase())
      .find((l) => ["ru", "en", "ja"].includes(l));
    if (!want || want === LANG) return;
    const link = document.querySelector(`.lang-switch a[data-lang="${want}"]`);
    const hint = { en: "This site is available in English:", ja: "このサイトは日本語でもご覧いただけます：", ru: "Сайт есть на русском:" }[want];
    if (!link || !hint) return;
    const box = document.createElement("div");
    box.className = "lang-hint";
    box.setAttribute("lang", want);
    const text = document.createElement("span");
    text.textContent = hint + " ";
    const a = document.createElement("a");
    a.href = link.getAttribute("href");
    a.textContent = link.getAttribute("title") + " →";
    a.addEventListener("click", () => store.set("lang", want));
    text.appendChild(a);
    const close = document.createElement("button");
    close.setAttribute("aria-label", "×");
    close.textContent = "×";
    close.addEventListener("click", () => { store.set("lang-hint-closed", "1"); box.remove(); });
    box.append(text, close);
    setTimeout(() => document.body.appendChild(box), 1200);
  })();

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
        const old = btn.textContent;
        btn.textContent = t.copied;
        setTimeout(() => (btn.textContent = old), 1400);
      } catch (_) {}
    })
  );

  // Форма заявки → /api/lead (Vercel Function → Telegram), запасной путь — письмо
  const form = document.querySelector("#contact-form");
  if (form) {
    const key = new URLSearchParams(location.search).get("type");
    const opt = key && form.querySelector(`option[data-key="${key}"]`);
    if (opt) opt.selected = true;

    const startedAt = Date.now();
    const status = document.querySelector("#form-status");
    const btn = document.querySelector("#submit-btn");

    const mailtoFallback = (d) => {
      const [fName, fContact, fType] = t.fields;
      const body =
        `${fName}: ${d.get("name")}\n${fContact}: ${d.get("contact")}\n${fType}: ${d.get("type")}\n\n${d.get("message")}`;
      location.href =
        `mailto:${EMAIL}?subject=` + encodeURIComponent(`${t.subject}: ${d.get("type")}`) + "&body=" + encodeURIComponent(body);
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
      payload.lang = LANG;
      btn.disabled = true;
      setStatus(t.sending);
      try {
        const r = await fetch("/api/lead", {
          method: "POST",
          headers: { "Content-Type": "application/json" },
          body: JSON.stringify(payload),
        });
        const res = await r.json().catch(() => ({}));
        if (r.ok && res.ok) {
          form.reset();
          setStatus(t.sent, "ok");
        } else if (r.status === 422) {
          setStatus(t.invalid, "err");
        } else {
          throw new Error(res.error || r.status);
        }
      } catch (err) {
        setStatus(t.fallback, "err");
        mailtoFallback(d);
      } finally {
        btn.disabled = false;
      }
    });
  }

  const y = document.querySelector("#year");
  if (y) y.textContent = new Date().getFullYear();
})();
