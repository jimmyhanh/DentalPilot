"use client";

import { useEffect, useState } from "react";

export default function Staff({ api }) {
  const [accounts, setAccounts] = useState([]);
  const [error, setError] = useState("");
  const [busy, setBusy] = useState(true);

  useEffect(() => {
    let active = true;
    api("/staff").then(
      (result) => { if (active) { setAccounts(result); setBusy(false); } },
      (error) => { if (active) { setError(error.message); setBusy(false); } },
    );
    return () => { active = false; };
  }, [api]);

  async function manage(change) {
    setBusy(true);
    setError("");
    try {
      await change();
      setAccounts(await api("/staff"));
    } catch (error) {
      setError(error.message);
    } finally {
      setBusy(false);
    }
  }

  function create(event) {
    event.preventDefault();
    const form = event.currentTarget;
    const fields = Object.fromEntries(new FormData(form));
    manage(async () => {
      await api("/staff", "POST", fields);
      form.reset();
    });
  }

  function revoke(account) {
    if (window.confirm(`Revoke access for ${account.email}?`)) {
      manage(async () => {
        await api(`/staff/${account.id}/revoke`, "POST");
        setAccounts((current) => current.map((entry) =>
          entry.id === account.id ? { ...entry, revoked: true } : entry
        ));
      });
    }
  }

  return (
    <div className="card">
      <h2>Staff accounts</h2>
      {error && <p role="alert">{error}</p>}
      <form onSubmit={create}>
        <label>Email<input name="email" type="email" required /></label>
        <label>Temporary password
          <input name="password" type="password" autoComplete="new-password"
            minLength={12} maxLength={128} required />
        </label>
        <label>Role
          <select name="role">
            <option>dentist</option>
            <option>assistant</option>
            <option>receptionist</option>
          </select>
        </label>
        <button disabled={busy}>Create staff</button>
      </form>
      {accounts.map((account) => (
        <article key={account.id}>
          <strong>{account.email}</strong>
          <p>{account.role} · {account.revoked ? "Revoked" : "Active"}</p>
          {!account.revoked && (
            <button disabled={busy} onClick={() => revoke(account)}>Revoke access</button>
          )}
        </article>
      ))}
    </div>
  );
}
