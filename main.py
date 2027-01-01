import mimetypes
import os
import flet as ft
import requests

API = os.getenv("PROPERTY_API_BASE", "https://property-api-4u36.onrender.com").rstrip("/")


def main(page: ft.Page):
    page.title = "Property Desk"
    page.scroll = ft.ScrollMode.AUTO
    page.horizontal_alignment = ft.CrossAxisAlignment.CENTER

    status = ft.Text()
    cards = ft.Column(spacing=8)

    # Property creation fields
    addr = ft.TextField(label="Address", col={"xs": 12, "md": 6})
    ptype = ft.TextField(label="Type (e.g. 2BHK, Plot)", col={"xs": 12, "md": 3})
    area = ft.TextField(label="Area (sq ft)", col={"xs": 12, "md": 3})

    # Manual Property ID entered by owner, tenant, or uploader
    pid = ft.TextField(label="Property ID (e.g. PROP-A1B2C3D4)", expand=True)

    # Owner self-entry fields
    oname = ft.TextField(label="Owner Name", col={"xs": 12, "md": 4})
    ophone = ft.TextField(label="Owner Phone", col={"xs": 12, "md": 4})
    oemail = ft.TextField(label="Owner Email", col={"xs": 12, "md": 4})

    # Tenant self-entry fields
    tname = ft.TextField(label="Tenant Name", col={"xs": 12, "md": 4})
    tphone = ft.TextField(label="Tenant Phone", col={"xs": 12, "md": 4})
    tid = ft.TextField(label="ID Proof", col={"xs": 12, "md": 4})

    def notify(msg, ok=True):
        status.value = msg
        status.color = ft.Colors.GREEN_700 if ok else ft.Colors.RED_700
        page.update()

    def get_pid():
        value = (pid.value or "").strip()
        if not value:
            notify("Enter a Property ID first.", ok=False)
            return None
        return value

    def use_pid(value):
        pid.value = value
        notify(f"Selected {value}")

    def refresh(e=None):
        try:
            props = requests.get(f"{API}/properties", timeout=(10,75)).json()
        except requests.RequestException as exc:
            return notify(f"API offline: {exc}", ok=False)

        cards.controls = [
            ft.Card(
                content=ft.ListTile(
                    title=ft.Text(f'{p["property_id"]} | {p["property_type"]} ({p["property_area"]} sq ft)'),
                    subtitle=ft.Text(
                        f'{p["address"]} | Owner: {p.get("owner_name") or "N/A"} | '
                        f'Tenants: {len(p.get("tenants", []))} | Media: {len(p.get("media", []))}'
                    ),
                    trailing=ft.TextButton("Use ID", on_click=lambda _, x=p["property_id"]: use_pid(x)),
                )
            )
            for p in props
        ]
        page.update()

    def save_data(url, payload, method="POST"):
        try:
            res = requests.request(method, url, json=payload, timeout=10)
            res.raise_for_status()
            notify("Saved!")
            refresh()
        except Exception as exc:
            notify(f"Error: {exc}", ok=False)

    # Register FilePicker service on the page before wiring upload handler
    picker = ft.FilePicker()
    page.services.append(picker)

    async def pick_and_upload(e):
        prop_code = get_pid()
        if not prop_code:
            return
        try:
            files = await picker.pick_files(
                allow_multiple=True,
                file_type=ft.FilePickerFileType.MEDIA,
            )
        except Exception as exc:
            return notify(f"Picker error: {exc}", ok=False)

        if not files:
            return notify("No file selected (or file path unavailable).", ok=False)

        try:
            uploaded = 0
            for f in files:
                if not f.path:
                    continue
                mime = mimetypes.guess_type(f.name)[0] or "image/jpeg"
                with open(f.path, "rb") as fh:
                    res = requests.post(
                        f"{API}/properties/{prop_code}/media",
                        files={"file": (f.name, fh, mime)},
                        timeout=60,
                    )
                    if not res.ok:
                        return notify(f"API {res.status_code}: {res.text}", ok=False)
                uploaded += 1
            notify(f"Uploaded {uploaded} file(s)!")
            refresh()
        except Exception as exc:
            notify(f"Upload failed: {exc}", ok=False)

    def on_update_owner(_):
        prop_code = get_pid()
        if prop_code:
            save_data(
                f"{API}/properties/{prop_code}/owner",
                {"owner_name": oname.value, "owner_phone": ophone.value, "owner_email": oemail.value},
                "PUT",
            )

    def on_add_tenant(_):
        prop_code = get_pid()
        if prop_code:
            save_data(
                f"{API}/properties/{prop_code}/tenants",
                {"tenant_name": tname.value, "tenant_phone": tphone.value, "id_proof": tid.value},
            )

    layout = ft.Container(
        width=760,
        padding=16,
        content=ft.Column(
            [
                status,
                ft.Text("1. Add Property", size=16, weight=ft.FontWeight.BOLD),
                ft.ResponsiveRow([addr, ptype, area]),
                ft.Button(
                    "Create Property",
                    on_click=lambda _: save_data(
                        f"{API}/properties",
                        {
                            "address": addr.value,
                            "property_type": ptype.value,
                            "property_area": float(area.value or 0),
                        },
                    ),
                ),
                ft.Divider(),
                ft.Text("2. Link Owner / Tenant / Media", size=16, weight=ft.FontWeight.BOLD),
                pid,
                ft.ResponsiveRow([oname, ophone, oemail]),
                ft.Button("Update Owner", on_click=on_update_owner),
                ft.ResponsiveRow([tname, tphone, tid]),
                ft.Row(
                    [
                        ft.Button("Add Tenant", on_click=on_add_tenant),
                        ft.OutlinedButton("Upload Photos / Videos", on_click=pick_and_upload),
                    ],
                    wrap=True,
                ),
                ft.Divider(),
                ft.Row(
                    [
                        ft.Text("All Properties", size=16, weight=ft.FontWeight.BOLD),
                        ft.OutlinedButton("Refresh", on_click=refresh),
                    ],
                    alignment=ft.MainAxisAlignment.SPACE_BETWEEN,
                ),
                cards,
            ],
            spacing=10,
        ),
    )

    page.add(layout)
    refresh()


ft.run(main)
