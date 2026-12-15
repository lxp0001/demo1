"use strict";

const form = document.querySelector("#login-form");
const usernameInput = document.querySelector("#username");
const passwordInput = document.querySelector("#password");
const statusMessage = document.querySelector("#form-status");
const loginButton = document.querySelector("#login-button");
const API_BASE = `${window.location.protocol}//${window.location.hostname}:${window.APP_CONFIG.apiPort}`;

form.addEventListener("submit", async (event) => {
  event.preventDefault();
  if (!form.reportValidity() || loginButton.disabled) return;

  loginButton.disabled = true;
  loginButton.textContent = "登录中…";
  statusMessage.textContent = "正在验证登录信息";
  statusMessage.classList.remove("error-text");

  try {
    const response = await fetch(`${API_BASE}/api/login`, {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      credentials: "include",
      body: JSON.stringify({
        username: usernameInput.value.trim(),
        password: passwordInput.value,
      }),
    });
    const result = await response.json().catch(() => null);

    if (!response.ok) {
      const serverMessage =
        result && typeof result.error === "string"
          ? result.error
          : `登录失败，服务返回异常（${response.status}），请稍后重试。`;
      statusMessage.textContent = serverMessage;
      statusMessage.classList.add("error-text");
      return;
    }

    if (!result || typeof result.user?.username !== "string") {
      statusMessage.textContent = "登录服务返回了无法识别的结果，请稍后重试。";
      statusMessage.classList.add("error-text");
      return;
    }

    window.location.assign("/app");
  } catch (_error) {
    statusMessage.textContent = "服务暂时无法连接，请检查网络后重试。";
    statusMessage.classList.add("error-text");
  } finally {
    loginButton.disabled = false;
    loginButton.textContent = "登录";
  }
});
