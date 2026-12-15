"use strict";

const currentUser = document.querySelector("#current-user");
const statusMessage = document.querySelector("#app-status");
const logoutButton = document.querySelector("#logout-button");

async function loadCurrentUser() {
  try {
    const response = await fetch("/api/me", { headers: { Accept: "application/json" } });
    if (response.status === 401) {
      window.location.replace("/");
      return;
    }
    if (!response.ok) throw new Error("用户信息暂时无法读取");

    const result = await response.json();
    currentUser.textContent = `当前用户：${result.user.username}`;
  } catch (_error) {
    currentUser.textContent = "当前用户信息暂时无法读取。";
    statusMessage.textContent = "请稍后刷新页面重试。";
    statusMessage.classList.add("error-text");
  }
}

logoutButton.addEventListener("click", async () => {
  logoutButton.disabled = true;
  logoutButton.textContent = "正在退出…";
  statusMessage.textContent = "正在结束本次登录";

  try {
    const response = await fetch("/api/logout", { method: "POST" });
    if (!response.ok) throw new Error("退出失败");
    window.location.replace("/");
  } catch (_error) {
    statusMessage.textContent = "退出暂时失败，请检查网络后重试。";
    statusMessage.classList.add("error-text");
    logoutButton.disabled = false;
    logoutButton.textContent = "退出登录";
  }
});

loadCurrentUser();
