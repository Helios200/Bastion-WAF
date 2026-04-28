FROM nginx:1.25-alpine

# Install ModSecurity
RUN apk add --no-cache \
    modsecurity \
    modsecurity-nginx \
    curl \
    && mkdir -p /var/log/modsecurity/

# Copy nginx configuration
COPY nginx/default.conf /etc/nginx/conf.d/default.conf

# Copy ModSecurity configurations
COPY modsecurity/modsecurity.conf /etc/modsecurity/modsecurity.conf
COPY modsecurity/crs-setup.conf /etc/modsecurity/crs-setup.conf
COPY modsecurity/custom-rules.conf /etc/modsecurity/custom-rules.conf

# Enable ModSecurity in nginx
RUN echo 'modsecurity on;' >> /etc/nginx/conf.d/default.conf && \
    echo 'modsecurity_rules_file /etc/modsecurity/modsecurity.conf;' >> /etc/nginx/conf.d/default.conf && \
    echo 'modsecurity_rules_file /etc/modsecurity/crs-setup.conf;' >> /etc/nginx/conf.d/default.conf && \
    echo 'modsecurity_rules_file /etc/modsecurity/custom-rules.conf;' >> /etc/nginx/conf.d/default.conf

# Health check
HEALTHCHECK --interval=10s --timeout=5s --retries=5 \
    CMD curl -f http://localhost:80 || exit 1

CMD ["nginx", "-g", "daemon off;"]
