import api from "./api";

export async function login(
  username: string,
  password: string,
  mfa: string
) {
  const response = await api.post("/auth/login", {
    username,
    password,
    mfa_code: mfa || null,
  });

  sessionStorage.setItem("token", response.data.access_token);
  return response.data;
}

export function logout() {
  sessionStorage.removeItem("token");
}
