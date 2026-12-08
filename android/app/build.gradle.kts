plugins {
    id("com.android.application")
    id("org.jetbrains.kotlin.android")
}

val apiBaseUrl = providers.gradleProperty("sunshineApiBaseUrl")
    .orElse("http://10.0.2.2:8000/api/v1/")
    .get()
    .let { if (it.endsWith("/")) it else "$it/" }
val webAppUrl = providers.gradleProperty("sunshineWebAppUrl")
    .orElse("http://127.0.0.1:5174/")
    .get()

android {
    namespace = "com.controlsunshine"
    compileSdk = 35

    defaultConfig {
        applicationId = "com.controlsunshine"
        minSdk = 24
        targetSdk = 35
        versionCode = 1
        versionName = "1.0"
        buildConfigField("String", "API_BASE_URL", "\"$apiBaseUrl\"")
        buildConfigField("String", "WEB_APP_URL", "\"$webAppUrl\"")
    }

    buildFeatures {
        buildConfig = true
    }

    compileOptions {
        sourceCompatibility = JavaVersion.VERSION_17
        targetCompatibility = JavaVersion.VERSION_17
    }

    kotlinOptions {
        jvmTarget = "17"
    }
}

dependencies {
    implementation("com.squareup.retrofit2:retrofit:2.11.0")
    implementation("com.squareup.retrofit2:converter-gson:2.11.0")
    implementation("org.jetbrains.kotlinx:kotlinx-coroutines-core:1.7.3")
}
