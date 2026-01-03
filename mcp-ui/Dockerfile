# Use Node.js 20 (Standard for Next.js)
FROM node:20-alpine

WORKDIR /app

# Copy package files
COPY package.json package-lock.json ./

# Install dependencies
RUN npm install

# Copy the rest of the app
COPY . .

# Build the Next.js app for production
#RUN npm run build

# Expose Next.js default port
EXPOSE 3000

# Start the app
CMD ["npm", "run", "dev"]