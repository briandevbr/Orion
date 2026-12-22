// Quais abas fechar: só as do endereço pedido. Host igual (sem o "www.") e o caminho começando igual:
// {host: "youtube.com", caminho: "/"} pega todo o YouTube; {host: "github.com", caminho: "/briandevbr"} pega
// só as páginas do seu perfil (e dos seus repositórios), nunca o GitHub inteiro.

const HOST_OK = /^[a-z0-9.-]{1,253}$/;

export function semWww(host) {
  return host.replace(/^www\./, "");
}

function dentro(caminho, base) {
  if (base === "/") return true;
  const b = base.replace(/\/+$/, "");
  return caminho === b || caminho.startsWith(b + "/");
}

export function alvosValidos(alvos) {
  if (!Array.isArray(alvos)) return [];
  return alvos.filter((a) => a && typeof a.host === "string" && HOST_OK.test(a.host)
    && typeof a.caminho === "string" && a.caminho.startsWith("/") && !/\s/.test(a.caminho));
}

export function abasPraFechar(abas, alvos) {
  const validos = alvosValidos(alvos);
  const ids = [];
  for (const aba of abas || []) {
    let url;
    try {
      url = new URL(aba.url || aba.pendingUrl || "");
    } catch {
      continue;
    }
    if (url.protocol !== "https:" && url.protocol !== "http:") continue;
    const host = semWww(url.hostname);
    if (validos.some((a) => semWww(a.host) === host && dentro(url.pathname, a.caminho))) ids.push(aba.id);
  }
  return ids;
}
