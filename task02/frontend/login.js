"use strict";

const form = document.querySelector("#login-form");
const usernameInput = document.querySelector("#username");
const passwordInput = document.querySelector("#password");
const statusMessage = document.querySelector("#form-status");
const loginButton = document.querySelector("#login-button");

form.addEventListener("submit", async (event) => {
  event.preventDefault();
  if (!form.reportValidity() || loginButton.disabled) return;

  loginButton.disabled = true;
  loginButton.textContent = "登录中…";
  statusMessage.textContent = "正在验证登录信息";
  statusMessage.classList.remove("error-text");

  try {
    const response = await fetch("/api/login", {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify({
        username: usernameInput.value.trim(),
        password: passwordInput.value,
      }),
    });
    const result = await response.json();

    if (!response.ok) {
      statusMessage.textContent = result.error || "登录失败，请检查输入后重试。";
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
