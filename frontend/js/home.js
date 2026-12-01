const slider = document.querySelector("[data-slider]");
const slides = [...slider.querySelectorAll("[data-slide]")];
const dots = [...slider.querySelectorAll("[data-dot]")];
const AUTOPLAY_MS = 6000;
let current = 0;
let timer;

function show(index) {
  current = (index + slides.length) % slides.length;
  slides.forEach((slide, i) => slide.classList.toggle("is-active", i === current));
  dots.forEach((dot, i) => dot.classList.toggle("is-active", i === current));
}

function restartAutoplay() {
  clearInterval(timer);
  if (!window.matchMedia("(prefers-reduced-motion: reduce)").matches) {
    timer = setInterval(() => show(current + 1), AUTOPLAY_MS);
  }
}

slider.querySelector("[data-prev]").addEventListener("click", () => {
  show(current - 1);
  restartAutoplay();
});

slider.querySelector("[data-next]").addEventListener("click", () => {
  show(current + 1);
  restartAutoplay();
});

dots.forEach((dot) => {
  dot.addEventListener("click", () => {
    show(Number(dot.dataset.dot));
    restartAutoplay();
  });
});

// Фото підставляються, лише якщо файл існує. Інакше лишається фірмовий фон.
document.querySelectorAll("[data-photo]").forEach((element) => {
  const img = new Image();
  img.onload = () => {
    element.style.backgroundImage = `url("${img.src}")`;
    element.classList.add("has-photo");
  };
  img.src = element.dataset.photo;
});

restartAutoplay();

// Показуємо графік на сьогодні і чи відкритий магазин зараз.
const todayRow = document.querySelector(".hours .is-today");
const todayValue = document.querySelector("[data-today]");
const openStatus = document.querySelector("[data-open-status] span");

function renderOpenStatus() {
  if (!todayRow || !todayValue) return;
  const hours = todayRow.lastElementChild.textContent;
  const [from, to] = hours.split(" - ").map((time) => {
    const [h, m] = time.split(":").map(Number);
    return h * 60 + m;
  });
  const now = new Date();
  const minutes = now.getHours() * 60 + now.getMinutes();
  const isOpen = minutes >= from && minutes < to;
  todayValue.textContent = hours;
  openStatus.textContent = isOpen ? t("Зараз відчинено", "Open now") : t("Зараз зачинено", "Closed now");
  openStatus.parentElement.classList.toggle("is-closed", !isOpen);
}

renderOpenStatus();
document.addEventListener("langchange", renderOpenStatus);
