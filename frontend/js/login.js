const loginForm = document.getElementById("login-form");

if (tokens.access) window.location.href = "profile.html";

const loginUrl = new URL(location.href);
if (loginUrl.searchParams.has("password_changed")) {
  document.querySelector("[data-password-changed]").hidden = false;
  loginUrl.searchParams.delete("password_changed");
  history.replaceState(history.state, "", loginUrl);
}

loginForm.addEventListener("submit", async (event) => {
  event.preventDefault();
  try {
    const data = await api("/auth/login", { method: "POST", body: formData(loginForm), auth: false });
    tokens.save(data);
    window.location.href = "profile.html";
  } catch (error) {
    if (error.status === 401) error.message = t("Неправильний телефон або пароль.", "Wrong phone number or password.");
    showErrors(loginForm, error);
  }
});
