# İstemci imajı iki aşamalıdır.
# 1. aşama: Node ile React uygulaması derlenir (npm run build → dist/).
# Yerelde istenen Node sürümüyle aynı ana sürüm: 24 (package.json en az 24.13.0 ister).
FROM node:24-alpine AS derleme
WORKDIR /uygulama

# Önce yalnız paket dosyaları: bağımlılıklar değişmedikçe npm ci önbellekten gelir.
# npm ci, package-lock.json'daki sürümleri birebir kurar.
COPY package.json package-lock.json ./
RUN npm ci

COPY . .
RUN npm run build

# 2. aşama: yalnız derlenmiş dosyalar ve nginx. Node, node_modules ve kaynak kod bu imaja girmez.
FROM nginx:1.30-alpine
COPY --from=derleme /uygulama/dist /usr/share/nginx/html
COPY nginx.conf /etc/nginx/conf.d/default.conf
EXPOSE 80
