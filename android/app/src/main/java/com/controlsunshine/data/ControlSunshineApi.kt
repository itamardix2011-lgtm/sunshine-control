package com.controlsunshine.data

import com.controlsunshine.BuildConfig
import retrofit2.Retrofit
import retrofit2.converter.gson.GsonConverterFactory
import retrofit2.http.Body
import retrofit2.http.Header
import retrofit2.http.POST

interface ControlSunshineApi {
    @POST("auth/login")
    suspend fun login(@Body request: LoginRequest): LoginResponse

    @POST("registros-contenedores")
    suspend fun registrarMovimiento(
        @Header("Authorization") authorization: String,
        @Body request: RegistrarMovimientoRequest,
    ): MovimientoContenedorResponse
}

object ControlSunshineApiClient {
    val service: ControlSunshineApi by lazy {
        Retrofit.Builder()
            .baseUrl(BuildConfig.API_BASE_URL)
            .addConverterFactory(GsonConverterFactory.create())
            .build()
            .create(ControlSunshineApi::class.java)
    }
}
