// Orion: fecha as abas que o Orion pede, conversando com a ponte (ponte.py) pelo native messaging.
// A ponte só repassa os endereços do SITES do ajustes.py; aqui só se fecha aba (nada de ler página ou histórico).
import { abasPraFechar } from "./combina.js";

const PONTE = "com.briandevbr.orion_abas";
let porta = null;

async function atender(pedido) {
  const resposta = { pedido: pedido && pedido.pedido, fechadas: 0 };
  try {
    const ids = abasPraFechar(await chrome.tabs.query({}), pedido && pedido.fechar);
    if (ids.length) await chrome.tabs.remove(ids);
    resposta.fechadas = ids.length;
  } catch (e) {
    resposta.erro = String(e);
  }
  try {
    porta && porta.postMessage(resposta);
  } catch {
    porta = null;
  }
}

function conectar() {
  if (porta) return;
  try {
    porta = chrome.runtime.connectNative(PONTE);
  } catch {
    porta = null;
    return;
  }
  porta.onMessage.addListener(atender);
  porta.onDisconnect.addListener(() => {
    porta = null;
  });
}

// Liga quando o Chrome abre, quando a extensão é instalada e, de garantia, a cada minuto (se a ponte caiu).
chrome.runtime.onStartup.addListener(conectar);
chrome.runtime.onInstalled.addListener(conectar);
chrome.alarms.create("orion-ponte", { periodInMinutes: 1 });
chrome.alarms.onAlarm.addListener(conectar);
conectar();
