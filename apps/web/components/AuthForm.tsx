"use client";

import Link from "next/link";
import { useRouter } from "next/navigation";
import { useState } from "react";
import { api, ApiError } from "@/lib/api";

export function AuthForm({ mode }: { mode: "login" | "register" }) {
  const router = useRouter();
  const [error, setError] = useState<string | null>(null);
  const [busy, setBusy] = useState(false);
  const register = mode === "register";

  async function onSubmit(e: React.FormEvent<HTMLFormElement>) {
    e.preventDefault();
    const f = new FormData(e.currentTarget);
    setBusy(true);
    setError(null);
    try {
      await api(register ? "/auth/register" : "/auth/login", {
        json: {
          email: f.get("email"),
          password: f.get("password"),
          ...(register ? { full_name: f.get("full_name"), whatsapp_number: f.get("whatsapp_number") || null } : {}),
        },
      });
      router.push("/free-ai-opinion");
    } catch (err) {
      setError(err instanceof ApiError ? err.message : "Something went wrong.");
    } finally {
      setBusy(false);
    }
  }

  const input = "mt-1 w-full rounded-md border border-ink/30 bg-white px-3 py-2";
  return (
    <form onSubmit={onSubmit} className="max-w-sm space-y-4" noValidate>
      {register && (
        <label className="block text-sm">Full name
          <input name="full_name" required maxLength={120} autoComplete="name" className={input} />
        </label>
      )}
      <label className="block text-sm">Email
        <input name="email" type="email" required autoComplete="email" className={input} />
      </label>
      <label className="block text-sm">Password{register && " (at least 10 characters)"}
        <input name="password" type="password" required minLength={register ? 10 : undefined}
          autoComplete={register ? "new-password" : "current-password"} className={input} />
      </label>
      {register && (
        <label className="block text-sm">WhatsApp number (optional, e.g. +919876543210)
          <input name="whatsapp_number" type="tel" autoComplete="tel" className={input} />
        </label>
      )}
      {error && <p role="alert" className="rounded border-l-4 border-red-700 bg-red-50 p-3 text-sm">{error}</p>}
      <button type="submit" disabled={busy} className="rounded-md bg-teal px-5 py-3 text-sm font-semibold text-white disabled:opacity-60">
        {busy ? "Please wait…" : register ? "Create account" : "Sign in"}
      </button>
      <p className="text-sm">
        {register ? <>Already registered? <Link className="underline" href="/login">Sign in</Link></> :
          <>New here? <Link className="underline" href="/register">Create an account</Link></>}
      </p>
    </form>
  );
}
