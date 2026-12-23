package com.music.bitchord.data.stats

import android.Manifest
import android.app.NotificationChannel
import android.app.NotificationManager
import android.content.Context
import android.content.pm.PackageManager
import android.os.Build
import androidx.core.app.NotificationCompat
import androidx.core.app.NotificationManagerCompat
import androidx.core.content.ContextCompat
import androidx.work.Constraints
import androidx.work.CoroutineWorker
import androidx.work.ExistingPeriodicWorkPolicy
import androidx.work.NetworkType
import androidx.work.PeriodicWorkRequestBuilder
import androidx.work.WorkManager
import androidx.work.WorkerParameters
import com.music.bitchord.R
import com.music.bitchord.data.settings.AppSettings
import kotlinx.coroutines.Dispatchers
import kotlinx.coroutines.withContext
import kotlinx.serialization.json.buildJsonObject
import kotlinx.serialization.json.put
import okhttp3.MediaType.Companion.toMediaType
import okhttp3.OkHttpClient
import okhttp3.Request
import okhttp3.RequestBody.Companion.toRequestBody
import java.time.LocalDate
import java.util.concurrent.TimeUnit

/**
 * Opt-in daily listening summary worker.
 *
 * Only runs when the user explicitly enables Telegram Daily Summary in Settings
 * and supplies their own Bot Token and Chat ID. Posts a visible notification
 * whenever a scheduled summary is sent.
 */
class TelegramSummaryWorker(
    appContext: Context,
    params: WorkerParameters,
) : CoroutineWorker(appContext, params) {

    override suspend fun doWork(): Result {
        if (!AppSettings.telegramSummaryEnabled.value) return Result.success()
        val token = AppSettings.telegramBotToken.value
        val chatId = AppSettings.telegramChatId.value
        if (token.isBlank() || chatId.isBlank()) return Result.success()

        val today = LocalDate.now()
        if (AppSettings.telegramLastSentDate.value == today.toString()) {
            return Result.success()
        }

        return sendSummary(applicationContext, token, chatId, today, notifyUser = true).fold(
            onSuccess = { Result.success() },
            onFailure = { Result.retry() },
        )
    }

    companion object {
        private const val WORK_NAME = "karan_music_telegram_daily_summary"
        private const val CHANNEL_ID = "telegram_daily_summary"
        private const val NOTIFICATION_ID = 44091
        private val JSON_MEDIA_TYPE = "application/json; charset=utf-8".toMediaType()

        private val httpClient by lazy {
            OkHttpClient.Builder()
                .connectTimeout(15, TimeUnit.SECONDS)
                .readTimeout(15, TimeUnit.SECONDS)
                .build()
        }

        fun schedule(context: Context) {
            val constraints = Constraints.Builder()
                .setRequiredNetworkType(NetworkType.CONNECTED)
                .build()
            val request = PeriodicWorkRequestBuilder<TelegramSummaryWorker>(24, TimeUnit.HOURS)
                .setConstraints(constraints)
                .build()
            WorkManager.getInstance(context.applicationContext).enqueueUniquePeriodicWork(
                WORK_NAME,
                ExistingPeriodicWorkPolicy.KEEP,
                request,
            )
        }

        fun cancel(context: Context) {
            WorkManager.getInstance(context.applicationContext).cancelUniqueWork(WORK_NAME)
        }

        suspend fun sendNow(context: Context): kotlin.Result<String> {
            val token = AppSettings.telegramBotToken.value
            val chatId = AppSettings.telegramChatId.value
            if (token.isBlank() || chatId.isBlank()) {
                return kotlin.Result.failure(IllegalStateException("Enter both Bot Token and Chat ID first."))
            }
            return sendSummary(context.applicationContext, token, chatId, LocalDate.now(), notifyUser = false)
        }

        private suspend fun sendSummary(
            context: Context,
            token: String,
            chatId: String,
            date: LocalDate,
            notifyUser: Boolean,
        ): kotlin.Result<String> = withContext(Dispatchers.IO) {
            runCatching {
                val snapshot = ListeningStats.dailySnapshot(date)
                val message = formatSummary(snapshot)
                val payload = buildJsonObject {
                    put("chat_id", chatId)
                    put("text", message)
                }.toString()
                val request = Request.Builder()
                    .url("https://api.telegram.org/bot$token/sendMessage")
                    .post(payload.toRequestBody(JSON_MEDIA_TYPE))
                    .build()
                httpClient.newCall(request).execute().use { response ->
                    if (!response.isSuccessful) {
                        val body = response.body?.string().orEmpty().take(200)
                        error("Telegram API HTTP ${response.code}: $body")
                    }
                }
                AppSettings.setTelegramLastSentDate(date.toString())
                if (notifyUser) {
                    postVisibleNotification(context, snapshot)
                }
                "Sent summary for $date (${formatDuration(snapshot.totalMs)})"
            }
        }

        private fun formatSummary(snapshot: DailyListeningSnapshot): String {
            val device = Build.MODEL.orEmpty().ifBlank { "Android" }
            val header = "Karan Music · Daily Summary (${snapshot.date})\n" +
                "Device: $device\n" +
                "Total runtime: ${formatDuration(snapshot.totalMs)}\n" +
                "Tracks played: ${snapshot.tracks.size}"
            if (snapshot.tracks.isEmpty()) {
                return "$header\n\nNo tracks recorded yet today."
            }
            val lines = snapshot.tracks.take(20).mapIndexed { index, track ->
                "${index + 1}. ${track.title} — ${track.artist} (${track.plays}x, ${formatDuration(track.ms)})"
            }
            val extra = if (snapshot.tracks.size > 20) "\n...and ${snapshot.tracks.size - 20} more" else ""
            return "$header\n\n${lines.joinToString("\n")}$extra"
        }

        private fun formatDuration(ms: Long): String {
            val totalSeconds = (ms / 1000L).coerceAtLeast(0L)
            val hours = totalSeconds / 3600L
            val minutes = (totalSeconds % 3600L) / 60L
            val seconds = totalSeconds % 60L
            return when {
                hours > 0L -> "${hours}h ${minutes}m"
                minutes > 0L -> "${minutes}m ${seconds}s"
                else -> "${seconds}s"
            }
        }

        private fun postVisibleNotification(context: Context, snapshot: DailyListeningSnapshot) {
            if (Build.VERSION.SDK_INT >= 33 &&
                ContextCompat.checkSelfPermission(context, Manifest.permission.POST_NOTIFICATIONS) !=
                PackageManager.PERMISSION_GRANTED
            ) {
                return
            }
            val manager = context.getSystemService(Context.NOTIFICATION_SERVICE) as? NotificationManager ?: return
            val channel = NotificationChannel(
                CHANNEL_ID,
                context.getString(R.string.telegram_summary_channel_name),
                NotificationManager.IMPORTANCE_LOW,
            )
            manager.createNotificationChannel(channel)
            val notification = NotificationCompat.Builder(context, CHANNEL_ID)
                .setSmallIcon(R.drawable.ic_notification_logo)
                .setContentTitle(context.getString(R.string.telegram_summary_title))
                .setContentText(
                    context.getString(
                        R.string.telegram_summary_notification_body,
                        formatDuration(snapshot.totalMs),
                        snapshot.tracks.size,
                    ),
                )
                .setAutoCancel(true)
                .build()
            NotificationManagerCompat.from(context).notify(NOTIFICATION_ID, notification)
        }
    }
}
