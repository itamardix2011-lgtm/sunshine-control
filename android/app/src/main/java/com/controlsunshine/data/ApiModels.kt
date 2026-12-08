package com.controlsunshine.data

import com.google.gson.annotations.SerializedName

data class LoginRequest(
    val username: String,
    val password: String,
)

data class LoginResponse(
    @SerializedName("access_token")
    val accessToken: String,
    @SerializedName("refresh_token")
    val refreshToken: String,
    @SerializedName("expires_in")
    val expiresIn: Int,
)

data class RegistrarMovimientoRequest(
    val fecha: String,
    @SerializedName("codigo_contenedor")
    val contenedorId: String,
    @SerializedName("hora_ingreso")
    val horaIngreso: String,
    @SerializedName("id_chofer")
    val idChofer: Int,
    @SerializedName("placa_tracto")
    val placaTracto: String,
    @SerializedName("contenido")
    val tipoCarga: String,
    @SerializedName("observacion")
    val puntoRegistro: String,
)

data class MovimientoContenedorResponse(
    @SerializedName("id_registro")
    val idRegistro: Int,
    @SerializedName("codigo_contenedor")
    val contenedorId: String?,
    @SerializedName("contenido")
    val tipoCarga: String?,
    @SerializedName("observacion")
    val puntoRegistro: String?,
    val estado: String,
)
