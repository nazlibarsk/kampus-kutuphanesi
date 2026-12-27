# Sunucu imajı: FastAPI uygulaması (uvicorn ile).
# Yerelde kullanılan Python sürümüyle aynı: 3.12. "slim" daha küçük bir Debian tabanıdır.
FROM python:3.12-slim
WORKDIR /uygulama

# Uygulama root olmayan bir kullanıcıyla çalışır; bir açık istismar edilse bile root yetkisi alınamaz.
RUN useradd --create-home uygulamaci && chown uygulamaci:uygulamaci /uygulama

# Önce yalnız paket listesi kopyalanır: kod değişince bu katman önbellekten gelir, pip yeniden çalışmaz.
# Yalnız çalışma paketleri kurulur; test paketleri (pytest, httpx) imaja girmez.
COPY requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt

COPY --chown=uygulamaci:uygulamaci app/ app/

# Veritabanı bu klasörde durur; docker-compose.yml buraya kalıcı bir hacim (volume) bağlar.
# Hacim bir klasöre bağlanır (tek dosyaya değil) ve ilk bağlanışta bu klasörün sahibini alır.
RUN mkdir veri && chown uygulamaci:uygulamaci veri
ENV VERITABANI_YOLU=/uygulama/veri/kutuphane.db

# Tarihler saat dilimsiz saklanır ve sunucunun Türkiye saatinde çalıştığı varsayılır.
# Konteyner varsayılan olarak UTC'dedir (3 saat geri); iade ve gecikme zamanları kaymasın diye.
ENV TZ=Europe/Istanbul

USER uygulamaci
EXPOSE 8000

# SECRET_KEY imaja yazılmaz; çalışırken docker-compose.yml'deki env_file ile sunucu/.env'den gelir.
# Açılışta: anahtar yoksa anlaşılır bir hata verip durur; varsa tohum verisini yükler (veritabanında
# veri varsa tohum hiçbir şeyi silmeden atlar) ve sunucuyu --reload olmadan başlatır.
# --host 0.0.0.0: konteynerin dışından (Docker'ın port yönlendirmesinden) gelen istekler de kabul edilir.
CMD ["sh", "-c", "if [ -z \"$SECRET_KEY\" ]; then echo 'HATA: SECRET_KEY yok. sunucu/.env dosyasi bulunamadi ya da SECRET_KEY satiri bos. README > Sifirdan kurulum > 2. .env dosyasi adimini yapin, sonra docker compose up --build komutunu yeniden calistirin.' >&2; exit 1; fi; python -m app.tohum && exec uvicorn app.main:app --host 0.0.0.0 --port 8000"]
