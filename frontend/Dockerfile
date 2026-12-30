FROM node:26-slim
WORKDIR /app
COPY package*.json ./
RUN npm ci --ignore-scripts
COPY src src
COPY static static
COPY vite.config.ts tsconfig.json ./
CMD ["npm","run","dev","--","--host","0.0.0.0"]
