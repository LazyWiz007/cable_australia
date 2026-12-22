# Cable Australia ERP demo

Settings, customisations and sample data for the Cable Australia demo on ERPNext v16 with Frappe CRM. All data is fictional. `CLAUDE.md` explains the business and the demo story.

## Set up a site

You need a Frappe v16 bench (frappe_docker development container) with `erpnext` and `crm` on branch `version-16`.

```bash
bench get-app <this repository>
bench --site development.localhost install-app cable_australia
bench --site development.localhost migrate
bench --site development.localhost execute cable_australia.demo.setup.run
```

Before opening the site, turn on developer mode and server scripts, and keep email off:

```bash
bench --site development.localhost set-config developer_mode 1
bench set-config -g server_script_enabled 1
bench --site development.localhost set-config mute_emails 1
```

When running frappe_docker without VS Code, publish ports 8000 and 9000 of the `frappe` service on `127.0.0.1` in `.devcontainer/docker-compose.yml`.
