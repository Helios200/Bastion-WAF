FROM owasp/modsecurity-crs:nginx-alpine

# Create log directory
RUN mkdir -p /var/log/modsecurity/

# Copy nginx configuration
COPY nginx/default.conf /etc/nginx/conf.d/default.conf

# Copy ModSecurity configurations
COPY modsecurity/modsecurity.conf /etc/modsecurity/modsecurity.conf
COPY modsecurity/crs-setup.conf /etc/modsecurity/crs-setup.conf
COPY modsecurity/custom-rules.conf /etc/modsecurity/custom-rules.conf

CMD ["nginx", "-g", "daemon off;"]
