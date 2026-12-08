# Android client

Open this directory in Android Studio and sync the Gradle project. The debug
APK opens the responsive web app in a WebView. Its default address is
`http://127.0.0.1:5174/`; set up USB port forwarding with
`adb reverse tcp:5174 tcp:5174` while the local Vite server is running. To use
another web app address, add this property to `gradle.properties`:

```properties
sunshineWebAppUrl=http://HOST:PORT/
```

The native API client also exposes `login` and `registrarMovimiento` for future
native screens. The movement request uses the existing
`POST /api/v1/registros-contenedores` contract:

- `contenedorId` maps to `codigo_contenedor`.
- `tipoCarga` maps to `contenido`.
- `puntoRegistro` maps to `observacion`.
- The request also needs `fecha`, `horaIngreso`, `idChofer`, and `placaTracto`.

Pass the login response's access token as a bearer token when registering a
movement:

```kotlin
val api = ControlSunshineApiClient.service
val session = api.login(LoginRequest(username, password))
val response = api.registrarMovimiento(
    authorization = "Bearer ${session.accessToken}",
    request = RegistrarMovimientoRequest(
        fecha = fecha,
        contenedorId = codigoContenedor,
        horaIngreso = horaIngreso,
        idChofer = idChofer,
        placaTracto = placaTracto,
        tipoCarga = tipoCarga,
        puntoRegistro = puntoRegistro,
    ),
)
```

Cleartext HTTP is enabled only for debug builds; use HTTPS for release
deployments.
