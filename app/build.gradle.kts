import java.util.Properties

plugins {
    alias(libs.plugins.android.application)
    alias(libs.plugins.kotlin.compose)
    alias(libs.plugins.ksp)
}

// Semnarea release: valorile vin din keystore.properties (in afara git-ului) sau din
// variabile de mediu (GitHub Actions). Vezi README -> "Semnarea APK-ului".
val keystoreProps = Properties().apply {
    val f = rootProject.file("keystore.properties")
    if (f.exists()) f.inputStream().use { load(it) }
}
fun signingValue(key: String, env: String): String? =
    keystoreProps.getProperty(key) ?: System.getenv(env)

android {
    namespace = "space.skipit.biblion"
    // Bibliotecile AndroidX actuale cer compilare cu API 37.1+ (nu schimba minSdk/targetSdk).
    compileSdk {
        version = release(37) { minorApiLevel = 2 }
    }

    defaultConfig {
        applicationId = "space.skipit.biblion"
        // minSdk 26 (Android 8.0): acopera ~97% din telefoanele Android active,
        // are java.time, iconite adaptive si suport Opus/Ogg fara biblioteci in plus.
        minSdk = 26
        targetSdk = 36
        // Versiunea vine din workflow-ul de release (-PversionName=1.2.3 -PversionCode=1002003);
        // build-urile locale raman 1.0.0 / 1.
        versionCode = (findProperty("versionCode") as String?)?.toInt() ?: 1
        versionName = (findProperty("versionName") as String?) ?: "1.0.0"
    }

    signingConfigs {
        create("release") {
            val storePath = signingValue("storeFile", "BIBLION_KEYSTORE")
            if (storePath != null) {
                storeFile = file(storePath)
                storePassword = signingValue("storePassword", "BIBLION_KEYSTORE_PASSWORD")
                keyAlias = signingValue("keyAlias", "BIBLION_KEY_ALIAS")
                keyPassword = signingValue("keyPassword", "BIBLION_KEY_PASSWORD")
            }
        }
    }

    buildTypes {
        release {
            isMinifyEnabled = true
            isShrinkResources = true
            proguardFiles(getDefaultProguardFile("proguard-android-optimize.txt"), "proguard-rules.pro")
            val rel = signingConfigs.getByName("release")
            signingConfig = if (rel.storeFile != null) rel else null
        }
    }

    compileOptions {
        sourceCompatibility = JavaVersion.VERSION_17
        targetCompatibility = JavaVersion.VERSION_17
    }

    buildFeatures {
        compose = true
    }

    androidResources {
        // baza de date si audio-ul se citesc direct din APK, fara recompresie
        noCompress += listOf("db", "ogg")
    }

    packaging {
        resources.excludes += "/META-INF/{AL2.0,LGPL2.1}"
    }
}

ksp {
    arg("room.generateKotlin", "true")
}

dependencies {
    implementation(libs.androidx.core.ktx)
    implementation(libs.androidx.activity.compose)
    implementation(libs.androidx.lifecycle.runtime.compose)
    implementation(libs.androidx.lifecycle.viewmodel.compose)
    implementation(libs.androidx.navigation.compose)
    implementation(platform(libs.compose.bom))
    implementation(libs.compose.ui)
    implementation(libs.compose.ui.tooling.preview)
    implementation(libs.compose.material3)
    implementation(libs.compose.material.icons.core)
    implementation(libs.room.runtime)
    implementation(libs.room.ktx)
    ksp(libs.room.compiler)
    implementation(libs.datastore.preferences)
    implementation(libs.media3.exoplayer)
    testImplementation(libs.junit)
    debugImplementation(libs.compose.ui.tooling)
}
