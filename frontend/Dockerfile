FROM node:20-alpine
WORKDIR /app
COPY package*.json ./
RUN npm install --no-audit --no-fund
COPY . .
CMD ["npx", "vite", "--host", "0.0.0.0", "--port", "5200"]
