FROM node:20-alpine AS build
WORKDIR /app
COPY package.json package-lock.json ./
RUN npm ci
COPY . .
ENV VITE_API_URL=/api/v1
RUN npm run build

FROM nginx:1.27-alpine
COPY nginx.conf.template /etc/nginx/templates/default.conf.template
ENV TRUSTED_INGRESS_CIDR=127.0.0.1
COPY --from=build /app/dist /usr/share/nginx/html
EXPOSE 80
