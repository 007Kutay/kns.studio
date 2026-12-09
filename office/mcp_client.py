"""MCP istemcisi: office.yaml'daki MCP server'ları başlatır, tool'larını ajanlara açar.

office.yaml:
  mcp_serverlar:
    git:   {komut: uvx, argumanlar: [mcp-server-git, --repository, .]}
    fetch: {komut: uvx, argumanlar: [mcp-server-fetch]}

agent.yaml:
  mcp:
    - {server: git, izinli: [git_status, git_log]}   # izinli yoksa server'ın tüm tool'ları
    - fetch

Ajan modeline tool adı "<server>__<tool>" olarak gider (ör. git__git_log).
Server'lar ilk ihtiyaçta başlar, süreç boyunca açık kalır. Başlamazsa ajan o tool'lar olmadan çalışır.
"""
from __future__ import annotations

import asyncio
import os
import threading
from pathlib import Path

AYIRAC = "__"


class MCPYoneticisi:
    def __init__(self, tanimlar: dict, kok: Path):
        self.tanimlar = tanimlar or {}
        self.kok = kok
        self._loop: asyncio.AbstractEventLoop | None = None
        self._kilit = threading.Lock()
        self._oturumlar: dict = {}
        self._araclar: dict[str, list] = {}
        self._kapat: dict[str, asyncio.Event] = {}
        self.hatalar: dict[str, str] = {}

    # --- arka plan olay döngüsü -----------------------------------------------
    def _dongu(self) -> asyncio.AbstractEventLoop:
        with self._kilit:
            if self._loop is None:
                self._loop = asyncio.new_event_loop()
                threading.Thread(target=self._loop.run_forever, name="mcp", daemon=True).start()
        return self._loop

    def _bekle(self, coro, timeout: float):
        return asyncio.run_coroutine_threadsafe(coro, self._dongu()).result(timeout)

    async def _sunucu(self, ad: str, hazir: asyncio.Future):
        from mcp import ClientSession, StdioServerParameters
        from mcp.client.stdio import stdio_client

        t = self.tanimlar[ad]
        params = StdioServerParameters(command=t.get("komut", "uvx"), args=[str(a) for a in t.get("argumanlar", [])],
                                       cwd=str(self.kok), env={**os.environ, **(t.get("ortam") or {})})
        try:
            with open(os.devnull, "w") as sessiz:
                async with stdio_client(params, errlog=sessiz) as (okuma, yazma):
                    async with ClientSession(okuma, yazma) as oturum:
                        await oturum.initialize()
                        araclar = (await oturum.list_tools()).tools
                        self._oturumlar[ad] = oturum
                        self._araclar[ad] = araclar
                        self._kapat[ad] = asyncio.Event()
                        hazir.set_result(True)
                        await self._kapat[ad].wait()
        except BaseException as e:  # noqa: BLE001 - server başlamazsa ofis durmasın
            while getattr(e, "exceptions", None):  # ExceptionGroup -> asıl hata
                e = e.exceptions[0]
            if not hazir.done():
                ipucu = " (klasör bir git deposu mu? `git init` / `git clone`)" if ad == "git" else ""
                hazir.set_exception(RuntimeError(f"{type(e).__name__}: {str(e)[:160]}{ipucu}"))
        finally:
            self._oturumlar.pop(ad, None)

    async def _baslat(self, ad: str, timeout: float):
        hazir = asyncio.get_running_loop().create_future()
        asyncio.get_running_loop().create_task(self._sunucu(ad, hazir))
        await asyncio.wait_for(hazir, timeout)

    def baslat(self, ad: str, timeout: float = 90) -> bool:
        if ad in self._oturumlar:
            return True
        if ad in self.hatalar:
            return False
        if ad not in self.tanimlar:
            self.hatalar[ad] = "office.yaml mcp_serverlar içinde tanımlı değil"
            return False
        try:
            self._bekle(self._baslat(ad, timeout), timeout + 5)
            return True
        except Exception as e:
            self.hatalar[ad] = str(e)[:200] or type(e).__name__
            return False

    # --- ajanlar için -------------------------------------------------------------
    def semalar(self, istekler: list) -> list[dict]:
        """agent.yaml mcp listesi -> OpenAI tool şemaları."""
        semalar = []
        for istek in istekler or []:
            ad, izinli = (istek, None) if isinstance(istek, str) else (istek["server"], istek.get("izinli"))
            if not self.baslat(ad):
                continue
            for t in self._araclar.get(ad, []):
                if izinli and t.name not in izinli:
                    continue
                semalar.append({"type": "function", "function": {
                    "name": f"{ad}{AYIRAC}{t.name}",
                    "description": f"[MCP:{ad}] {(t.description or '')[:900]}",
                    "parameters": t.input_schema or {"type": "object", "properties": {}}}})
        return semalar

    def cagir(self, tam_ad: str, argumanlar: dict, timeout: float = 60):
        ad, _, arac = tam_ad.partition(AYIRAC)
        oturum = self._oturumlar.get(ad)
        if oturum is None:
            return {"hata": f"MCP server '{ad}' açık değil"}
        try:
            sonuc = self._bekle(oturum.call_tool(arac, argumanlar), timeout)
        except Exception as e:
            return {"hata": f"{type(e).__name__}: {str(e)[:200]}"}
        metin = "\n".join(getattr(c, "text", "") for c in (getattr(sonuc, "content", None) or []))
        return {"hata": metin[:4000]} if getattr(sonuc, "is_error", False) else {"sonuc": metin[:12000]}

    def durum(self) -> dict:
        return {ad: ("açık" if ad in self._oturumlar else f"hata: {self.hatalar[ad]}" if ad in self.hatalar else "başlamadı")
                for ad in self.tanimlar}

    def kapat(self):
        if self._loop is None:
            return
        for ev in list(self._kapat.values()):
            self._loop.call_soon_threadsafe(ev.set)


_YONETICI: MCPYoneticisi | None = None


def yonetici(tanimlar: dict | None = None, kok: Path | None = None) -> MCPYoneticisi:
    global _YONETICI
    if _YONETICI is None:
        from office.config import ROOT, load_office
        _YONETICI = MCPYoneticisi(tanimlar if tanimlar is not None else load_office().get("mcp_serverlar", {}), kok or ROOT)
    return _YONETICI
