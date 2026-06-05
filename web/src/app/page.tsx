import { createSupabaseClient } from "@/lib/supabase";

type ClienteRow = {
  codcli: string;
  nomcli: string | null;
  ape1cli: string | null;
  tel1cli: string | null;
  email: string | null;
};

async function loadClientes() {
  try {
    const supabase = createSupabaseClient();
    const { data, error, count } = await supabase
      .from("clientes")
      .select("codcli, nomcli, ape1cli, tel1cli, email", { count: "exact" })
      .order("nomcli", { ascending: true })
      .limit(20);

    if (error) {
      return { error: error.message, clientes: [] as ClienteRow[], total: 0 };
    }
    return { error: null, clientes: (data ?? []) as ClienteRow[], total: count ?? 0 };
  } catch (e) {
    return {
      error: e instanceof Error ? e.message : "Error de conexión",
      clientes: [] as ClienteRow[],
      total: 0,
    };
  }
}

export default async function Home() {
  const { error, clientes, total } = await loadClientes();

  return (
    <div className="min-h-screen bg-zinc-50 text-zinc-900">
      <header className="border-b bg-white px-6 py-4">
        <h1 className="text-xl font-semibold">DunaWeb</h1>
        <p className="text-sm text-zinc-500">
          WebApp sobre réplica Supabase de Style DunaSoft (DBF master)
        </p>
      </header>

      <main className="mx-auto max-w-4xl p-6 space-y-6">
        <section className="rounded-lg border bg-white p-5 shadow-sm">
          <h2 className="font-medium mb-2">Estado de conexión</h2>
          {error ? (
            <p className="text-sm text-amber-700 bg-amber-50 border border-amber-200 rounded p-3">
              {error}. Asegúrate de tener{" "}
              <code className="text-xs">supabase start</code>, migraciones aplicadas y{" "}
              <code className="text-xs">duna_sync.py</code> ejecutado.
            </p>
          ) : (
            <p className="text-sm text-green-700">
              Conectado. Clientes en réplica: <strong>{total}</strong>
            </p>
          )}
        </section>

        <section className="rounded-lg border bg-white shadow-sm overflow-hidden">
          <div className="border-b px-5 py-3 font-medium">Clientes (muestra)</div>
          <table className="w-full text-sm">
            <thead className="bg-zinc-100 text-left">
              <tr>
                <th className="px-4 py-2">Código</th>
                <th className="px-4 py-2">Nombre</th>
                <th className="px-4 py-2">Teléfono</th>
                <th className="px-4 py-2">Email</th>
              </tr>
            </thead>
            <tbody>
              {clientes.length === 0 ? (
                <tr>
                  <td colSpan={4} className="px-4 py-6 text-zinc-500 text-center">
                    Sin datos. Ejecuta sync y recarga.
                  </td>
                </tr>
              ) : (
                clientes.map((c) => (
                  <tr key={c.codcli} className="border-t">
                    <td className="px-4 py-2 font-mono text-xs">{c.codcli?.trim()}</td>
                    <td className="px-4 py-2">
                      {[c.nomcli, c.ape1cli].filter(Boolean).join(" ").trim()}
                    </td>
                    <td className="px-4 py-2">{c.tel1cli?.trim()}</td>
                    <td className="px-4 py-2">{c.email?.trim()}</td>
                  </tr>
                ))
              )}
            </tbody>
          </table>
        </section>

        <section className="text-xs text-zinc-500 space-y-1">
          <p>Parámetros URL desde Dunasoft: <code>?codcli=&amp;usuario=</code></p>
          <p>Supabase schema: <code>dunasoft</code> · Fuente de verdad: DBF FoxPro</p>
        </section>
      </main>
    </div>
  );
}
