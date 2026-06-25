FROM node:20-alpine

WORKDIR /app

# Copy package descriptors and lockfile
COPY package.json package-lock.json* ./
RUN npm install

# Copy frontend source files
COPY . .

# Build Next.js production bundle
RUN npm run build

EXPOSE 3000

CMD ["npm", "start"]
