# AI News Digest

Een slimme nieuws-aggregator die het laatste AI-nieuws en video's verzamelt en presenteert in een mooie, moderne webinterface.

## Installatie

1.  Zorg dat Python geïnstalleerd is.
2.  Installeer de benodigde pakketten:
    ```bash
    pip install -r requirements.txt
    ```

## Gebruik

*   **Starten**: Dubbelklik op `run_digest_gui.bat`. Dit start de webserver en opent de applicatie in je browser.
*   **Snelkoppeling maken**: Rechtsklik op `create_shortcut.ps1` en kies "Run with PowerShell" om een snelkoppeling op je bureaublad te plaatsen.

## Automatisch starten

Wil je dat deze app start als je inlogt?
1.  Rechtsklik op `setup_autostart.ps1`
2.  Kies "Run with PowerShell"

## Structuur

*   `web.py`: De hoofdapplicatie (webserver).
*   `digest.py`: Logica voor het ophalen van nieuws.
*   `run_*.bat`: Helper scripts om de app te starten.
