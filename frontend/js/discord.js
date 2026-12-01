const discordStatus = document.getElementById("discord-status");
const discordCode = document.getElementById("discord-code");
const discordCommand = document.getElementById("discord-command");
const discordInvite = document.getElementById("discord-invite");
const linkButton = document.getElementById("discord-link");
const unlinkButton = document.getElementById("discord-unlink");

function renderDiscord({ linked, invite_url: inviteUrl }) {
  discordStatus.textContent = linked
    ? "Discord прив’язано. Сповіщення про замовлення приходитимуть в особисті повідомлення."
    : "Discord не прив’язано.";
  linkButton.hidden = linked;
  unlinkButton.hidden = !linked;
  discordCode.hidden = true;
  discordInvite.href = inviteUrl || "#";
}

async function loadDiscord() {
  try {
    renderDiscord(await api("/discord/link"));
  } catch (error) {
    discordStatus.textContent = error.message;
  }
}

linkButton.addEventListener("click", async () => {
  try {
    const data = await api("/discord/link-code", { method: "POST" });
    discordCommand.textContent = `/link ${data.code}`;
    discordInvite.href = data.invite_url || "#";
    discordCode.hidden = false;
  } catch (error) {
    discordStatus.textContent = error.message;
  }
});

unlinkButton.addEventListener("click", async () => {
  try {
    await api("/discord/link", { method: "DELETE" });
    loadDiscord();
  } catch (error) {
    discordStatus.textContent = error.message;
  }
});

loadDiscord();
