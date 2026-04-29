FROM owasp/modsecurity-crs:nginx-alpine

USER root

# Install envsubst (part of gettext) to allow env-var substitution in nginx config
RUN apk add --no-cache gettext

# Create log directory
RUN mkdir -p /var/log/modsecurity/

# Copy nginx config TEMPLATE (uses $UPSTREAM_URL placeholder)
COPY nginx/default.conf.template /etc/nginx/templates/default.conf.template

# Copy ModSecurity configurations
COPY modsecurity/modsecurity.conf /etc/modsecurity/modsecurity.conf
COPY modsecurity/crs-setup.conf /etc/modsecurity/crs-setup.conf
COPY modsecurity/custom-rules.conf /etc/modsecurity/custom-rules.conf


