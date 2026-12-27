// Общая логика для всех страниц и языков (язык берётся из <html lang>)
(function () {
  "use strict";

  const LANG = (document.documentElement.lang || "ru").slice(0, 2);
  const EMAIL = "roucke013@gmail.com";

  // Тексты формы заявки
  const T = {
    ru: {
      copied: "скопировано", sending: "Отправляем…",
      sent: "Заявка у нас. Ответим в течение рабочего дня", via: " — в {ch}.", anyway: ".",
      again: "Отправить ещё одну", doneTitle: "Спасибо!",
      invalid: "Опишите задачу хотя бы парой предложений.", invalidContact: "Оставьте email, @telegram или телефон — иначе мы не сможем ответить.",
      invalidConsent: "Отметьте согласие на обработку данных.",
      fallback: "Не получилось отправить напрямую — открываем почту с готовым письмом.",
      subject: "Заявка с сайта PrismX", fields: ["Что нужно", "Имя", "Контакт", "Сроки", "Бюджет"],
    },
    en: {
      copied: "copied", sending: "Sending…",
      sent: "Got it. We'll reply within one business day", via: " via {ch}.", anyway: ".",
      again: "Send another one", doneTitle: "Thank you!",
      invalid: "Please describe the task in a couple of sentences.", invalidContact: "Leave an email, @telegram or phone so we can reply.",
      invalidConsent: "Please tick the consent box.",
      fallback: "Couldn't send it directly — opening your email app with a ready message.",
      subject: "Request from the PrismX website", fields: ["Need", "Name", "Contact", "Timeline", "Budget"],
    },
    ja: {
      copied: "コピーしました", sending: "送信中…",
      sent: "受け付けました。1営業日以内にご連絡します", via: "（{ch}）。", anyway: "。",
      again: "もう一件送る", doneTitle: "ありがとうございます",
      invalid: "課題を簡単にご記入ください。", invalidContact: "ご返信のため、メール・@telegram・電話番号のいずれかをご記入ください。",
      invalidConsent: "同意欄にチェックしてください。",
      fallback: "直接送信できなかったため、メールアプリを開きます。",
      subject: "PrismX ウェブサイトからのお問い合わせ", fields: ["ご相談内容", "お名前", "連絡先", "時期", "ご予算"],
    },
    ko: {
      copied: "복사됨", sending: "보내는 중…",
      sent: "접수되었습니다. 영업일 기준 하루 안에 답변드리겠습니다", via: " ({ch}).", anyway: ".",
      again: "하나 더 보내기", doneTitle: "감사합니다!",
      invalid: "과제를 두세 문장으로 적어 주세요.", invalidContact: "답변을 위해 이메일, @telegram 또는 전화번호를 남겨 주세요.",
      invalidConsent: "동의란에 체크해 주세요.",
      fallback: "바로 보내지 못해 메일 앱을 엽니다.",
      subject: "PrismX 웹사이트 문의", fields: ["서비스", "이름", "연락처", "일정", "예산"],
    },
    zh: {
      copied: "已复制", sending: "正在发送…",
      sent: "已收到。我们会在一个工作日内回复", via: "（{ch}）。", anyway: "。",
      again: "再提交一条", doneTitle: "谢谢！",
      invalid: "请用几句话描述您的需求。", invalidContact: "请留下邮箱、@telegram 或电话，以便我们回复。",
      invalidConsent: "请勾选同意。",
      fallback: "无法直接发送，正在打开邮件应用。",
      subject: "来自 PrismX 网站的咨询", fields: ["服务", "称呼", "联系方式", "时间", "预算"],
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
      .find((l) => ["ru", "en", "ja", "ko", "zh"].includes(l));
    if (!want || want === LANG) return;
    const link = document.querySelector(`.lang-switch a[data-lang="${want}"]`);
    const hint = { en: "This site is available in English:", ja: "このサイトは日本語でもご覧いただけます：", ko: "이 사이트는 한국어로도 제공됩니다:", zh: "本网站提供简体中文版：", ru: "Сайт есть на русском:" }[want];
    if (!link || !hint) return;
    const box = document.createElement("div");
    box.className = "lang-hint";
    box.setAttribute("lang", want === "zh" ? "zh-Hans" : want);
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

  // Форма заявки → /api/lead (сервер пересылает в Telegram и ничего не хранит).
  // Если сервер недоступен — открываем почту с готовым письмом.
  const form = document.querySelector("#contact-form");
  if (form) {
    const status = document.querySelector("#form-status");
    const btn = document.querySelector("#submit-btn");
    const card = document.querySelector("#lead-card");
    const startedAt = Date.now();
    const DRAFT = "lead-draft"; // в браузере храним только черновик задачи — без имени и контактов
    const setStatus = (text, kind) => { status.textContent = text; status.className = "form-status " + (kind || "muted"); };
    const label = (name) => {
      const el = form.querySelector(`[name="${name}"]:checked`) || form.elements[name];
      if (!el) return "";
      if (el.tagName === "SELECT") return el.value ? el.options[el.selectedIndex].text : "";
      const span = el.closest && el.closest("label") && el.closest("label").querySelector("span");
      return span ? span.textContent : el.value;
    };

    // ?type=project — выбрать услугу; иначе — услугу из черновика
    let draft = {};
    try { draft = JSON.parse(store.get(DRAFT) || "{}"); } catch (_) {}
    const key = new URLSearchParams(location.search).get("type") || draft.type;
    const radio = key && form.querySelector(`input[name="type"][data-key="${key}"]`);
    if (radio) radio.checked = true;
    if (draft.message) form.elements.message.value = draft.message;
    form.addEventListener("change", () => { if (status.classList.contains("err")) setStatus(""); });
    form.addEventListener("input", () => {
      const r = form.querySelector('input[name="type"]:checked');
      store.set(DRAFT, JSON.stringify({ type: r && r.dataset.key, message: form.elements.message.value.slice(0, 3000) }));
    });

    // По контакту угадываем удобный канал, если человек его не выбрал
    const contact = form.elements.contact;
    contact.addEventListener("blur", () => {
      const anyCh = form.querySelector('input[name="channel"][value="Любой"]');
      if (!anyCh || !anyCh.checked) return;
      const v = contact.value.trim();
      const pick = v.startsWith("@") || /t\.me\//.test(v) ? "Telegram" : /@.+\./.test(v) ? "Почта" : "";
      const r = pick && form.querySelector(`input[name="channel"][value="${pick}"]`);
      if (r) r.checked = true;
    });

    const check = () => {
      form.querySelectorAll(".invalid").forEach((el) => el.classList.remove("invalid"));
      const msg = form.elements.message, c = form.elements.contact;
      if (msg.value.trim().length < 10) { msg.classList.add("invalid"); msg.focus(); return t.invalid; }
      if (c.value.trim().length < 3) { c.classList.add("invalid"); c.focus(); return t.invalidContact; }
      if (!form.elements.consent.checked) { form.elements.consent.focus(); return t.invalidConsent; }
      return "";
    };

    const mailtoFallback = () => {
      const [fType, fName, fContact, fWhen, fBudget] = t.fields;
      const body = `${fType}: ${label("type")}\n${fName}: ${form.elements.name.value}\n${fContact}: ${contact.value} (${label("channel")})\n` +
        `${fWhen}: ${label("when") || "—"}\n${fBudget}: ${label("budget") || "—"}\n\n${form.elements.message.value}`;
      location.href = `mailto:${EMAIL}?subject=` + encodeURIComponent(`${t.subject}: ${label("type")}`) + "&body=" + encodeURIComponent(body);
    };

    const chosenChannel = () => {
      const ch = form.querySelector('input[name="channel"]:checked');
      return ch && ch.value !== "Любой" ? label("channel") : "";
    };
    const done = (chText) => {
      const box = document.createElement("div");
      box.className = "lead-done";
      const h = document.createElement("p"); h.className = "big"; h.textContent = t.doneTitle;
      const p = document.createElement("p"); p.textContent = t.sent + (chText ? t.via.replace("{ch}", chText) : t.anyway);
      const again = document.createElement("button"); again.type = "button"; again.className = "btn"; again.textContent = t.again;
      again.style.marginTop = "18px";
      again.addEventListener("click", () => { box.remove(); form.hidden = false; form.elements.message.focus(); });
      box.append(h, p, again);
      form.hidden = true;
      card.appendChild(box);
    };

    form.addEventListener("submit", async (e) => {
      e.preventDefault();
      const problem = check();
      if (problem) { setStatus(problem, "err"); return; }
      const payload = Object.fromEntries(new FormData(form).entries());
      payload.started_at = startedAt;
      payload.lang = LANG;
      btn.disabled = true;
      setStatus(t.sending);
      try {
        const r = await fetch("/api/lead", { method: "POST", headers: { "Content-Type": "application/json" }, body: JSON.stringify(payload) });
        const res = await r.json().catch(() => ({}));
        if (r.ok && res.ok) {
          const chText = chosenChannel();
          store.set(DRAFT, "");
          form.reset();
          setStatus("");
          done(chText);
        } else if (r.status === 422) {
          setStatus(/consent/.test(res.error || "") ? t.invalidConsent : /contact/.test(res.error || "") ? t.invalidContact : t.invalid, "err");
        } else {
          throw new Error(res.error || r.status);
        }
      } catch (_) {
        setStatus(t.fallback, "err");
        mailtoFallback();
      } finally {
        btn.disabled = false;
      }
    });
  }

  // Кнопка «Сохранить в PDF / распечатать» на странице договора
  document.querySelectorAll("[data-print]").forEach((b) => b.addEventListener("click", () => window.print()));

  const y = document.querySelector("#year");
  if (y) y.textContent = new Date().getFullYear();
})();
