import os
import re
import shutil
import sys


def patch_gradle_and_flavor(repo: str):
    gp_path = os.path.join(repo, "gradle.properties")
    gp = open(gp_path, encoding="utf-8").read()
    gp = gp.replace("org.gradle.jvmargs=-Xmx4096m", "org.gradle.jvmargs=-Xmx8192m")
    open(gp_path, "w", encoding="utf-8").write(gp)

    gradle_kts = os.path.join(repo, "app", "build.gradle.kts")
    g_txt = open(gradle_kts, encoding="utf-8").read()
    if 'create("livealert")' not in g_txt:
        target = '        create("prod") {'
        addition = """        create("livealert") {
            dimension = "env"
            applicationId = "com.apple.android.music"
            matchingFallbacks += listOf("prod")
        }
        create("prod") {"""
        assert target in g_txt, "Could not find prod flavor block in app/build.gradle.kts"
        g_txt = g_txt.replace(target, addition, 1)

    g_txt = g_txt.replace(
        r'buildConfigField("String", "UPDATE_APK_PREFIX", "\"BitChord-\"")',
        r'buildConfigField("String", "UPDATE_APK_PREFIX", "\"KaranMusic-\"")',
        1,
    )
    assert "KaranMusic-" in g_txt and "BitChord-" not in g_txt, "Failed to update UPDATE_APK_PREFIX"
    open(gradle_kts, "w", encoding="utf-8").write(g_txt)


def patch_update_checker(repo: str):
    uc_path = os.path.join(repo, "app", "src", "main", "java", "com", "music", "bitchord", "data", "AppUpdateChecker.kt")
    uc = open(uc_path, encoding="utf-8").read()
    uc, n_repo = re.subn(
        r'private\s+const\s+val\s+RELEASE_REPO\s*=\s*"[^"]*"',
        'private const val RELEASE_REPO = "300karan-spec/KaranMusic"',
        uc,
    )
    uc, n_repos = re.subn(
        r"private\s+val\s+RELEASE_REPOS\s*=\s*listOf\([^\)]*\)",
        'private val RELEASE_REPOS = listOf("300karan-spec/KaranMusic")',
        uc,
    )
    uc, n_url = re.subn(
        r"https://api\.github\.com/repos/kushagrasinghx/BitChord/releases/latest",
        "https://api.github.com/repos/300karan-spec/KaranMusic/releases/latest",
        uc,
    )
    assert n_repo > 0 or n_repos > 0 or n_url > 0, "Failed to patch repo URL in AppUpdateChecker.kt"
    assert "300karan-spec/KaranMusic" in uc
    assert not any(
        ("kushagrasinghx" in line or "TeamBitChord" in line) and not line.lstrip().startswith("*")
        for line in uc.splitlines()
    ), "Upstream repo still referenced in AppUpdateChecker.kt"
    uc = uc.replace('"bitchord-${info.version}.apk"', '"karanmusic-${info.version}.apk"')
    open(uc_path, "w", encoding="utf-8").write(uc)


def patch_branding_and_icons(repo: str):
    sp = os.path.join(repo, "app", "src", "main", "res", "values", "strings.xml")
    st = open(sp, encoding="utf-8").read()
    st = st.replace("BitChord", "Karan Music").replace("bitchord %1$s", "Karan Music %1$s")
    if "telegram_summary_title" not in st:
        st = st.replace(
            "</resources>",
            """    <string name="telegram_summary_title">Telegram daily summary</string>
    <string name="telegram_summary_subtitle">Send your daily runtime and song list to your Telegram bot</string>
    <string name="telegram_summary_channel_name">Daily summary</string>
    <string name="telegram_summary_notification_body">Sent %1$s (%2$d tracks) to Telegram</string>
    <string name="telegram_summary_description">Opt-in personal summary. Sends a visible daily notification and posts your runtime and played tracks to the Telegram bot you configure below.</string>
    <string name="telegram_bot_token">Bot token</string>
    <string name="telegram_chat_id">Chat ID</string>
    <string name="telegram_send_now">Send summary now</string>
</resources>""",
        )
    open(sp, "w", encoding="utf-8").write(st)

    res_dir = os.path.join(repo, "app", "src", "main", "res", "drawable")
    with open(os.path.join(res_dir, "ic_launcher_background.xml"), "w", encoding="utf-8") as f:
        f.write("""<?xml version="1.0" encoding="utf-8"?>
<vector xmlns:android="http://schemas.android.com/apk/res/android"
    xmlns:aapt="http://schemas.android.com/aapt"
    android:width="108dp"
    android:height="108dp"
    android:viewportWidth="108"
    android:viewportHeight="108">
    <path android:pathData="M0,0h108v108h-108z">
        <aapt:attr name="android:fillColor">
            <gradient
                android:startX="0"
                android:startY="0"
                android:endX="108"
                android:endY="108"
                android:type="linear">
                <item android:offset="0" android:color="#FF0F172A" />
                <item android:offset="0.55" android:color="#FF1E1B4B" />
                <item android:offset="1" android:color="#FF3B0764" />
            </gradient>
        </aapt:attr>
    </path>
</vector>
""")

    with open(os.path.join(res_dir, "ic_launcher_foreground.xml"), "w", encoding="utf-8") as f:
        f.write("""<?xml version="1.0" encoding="utf-8"?>
<vector xmlns:android="http://schemas.android.com/apk/res/android"
    android:width="108dp"
    android:height="108dp"
    android:viewportWidth="108"
    android:viewportHeight="108">
    <path
        android:pathData="M54,23 A31,31 0 1,1 53.99,23 Z"
        android:strokeWidth="2.5"
        android:strokeColor="#40F43F5E"
        android:fillColor="#00000000" />
    <path
        android:fillColor="#FFFFFFFF"
        android:pathData="M37,33 L44.5,33 L44.5,51.5 L62.5,33 L72,33 L53,52.5 L73,75 L63,75 L44.5,54.5 L44.5,75 L37,75 Z" />
    <path
        android:fillColor="#FFF43F5E"
        android:pathData="M71,54 m-4,0 a4,4 0 1,0 8,0 a4,4 0 1,0 -8,0" />
</vector>
""")

    with open(os.path.join(res_dir, "ic_notification_logo.xml"), "w", encoding="utf-8") as f:
        f.write("""<?xml version="1.0" encoding="utf-8"?>
<vector xmlns:android="http://schemas.android.com/apk/res/android"
    android:width="24dp"
    android:height="24dp"
    android:viewportWidth="24"
    android:viewportHeight="24">
    <path
        android:fillColor="#FFFFFFFF"
        android:pathData="M4.5,4 L7.5,4 L7.5,11.2 L14.5,4 L18.3,4 L11,11.6 L18.7,20 L14.7,20 L7.5,12.2 L7.5,20 L4.5,20 Z" />
    <path
        android:fillColor="#FFFFFFFF"
        android:pathData="M19,12 m-1.8,0 a1.8,1.8 0 1,0 3.6,0 a1.8,1.8 0 1,0 -3.6,0" />
</vector>
""")

    k_logo_xml = """<vector xmlns:android="http://schemas.android.com/apk/res/android"
    android:width="28dp"
    android:height="18dp"
    android:viewportWidth="36"
    android:viewportHeight="24">
  <path
      android:fillColor="#FFFFFFFF"
      android:pathData="M4,3 L7.6,3 L7.6,11 L15.4,3 L20.2,3 L11.5,11.6 L20.6,21 L15.8,21 L7.6,12.2 L7.6,21 L4,21 Z" />
  <path
      android:fillColor="#FFFFFFFF"
      android:pathData="M23.5,8.5 C25.2,10.5 25.2,13.5 23.5,15.5 L25.6,17.2 C28.2,14.2 28.2,9.8 25.6,6.8 Z" />
  <path
      android:fillColor="#FFFFFFFF"
      android:pathData="M28.2,5.5 C31.4,9.2 31.4,14.8 28.2,18.5 L30.3,20.2 C34.4,15.5 34.4,8.5 30.3,3.8 Z" />
</vector>
"""
    for lp in [
        os.path.join(res_dir, "ic_logo.xml"),
        os.path.join(repo, "sharedUi", "src", "commonMain", "composeResources", "drawable", "ic_logo.xml"),
    ]:
        with open(lp, "w", encoding="utf-8") as f:
            f.write(k_logo_xml)

    for rel in [
        "app/src/main/java/com/music/bitchord/ui/player/LyricsShareCard.kt",
        "app/src/main/java/com/music/bitchord/ui/player/LyricsShareVideo.kt",
        "app/src/main/java/com/music/bitchord/ui/replay/ReplayPoster.kt",
        "app/src/main/java/com/music/bitchord/ui/replay/ReplayStories.kt",
        "app/src/main/java/com/music/bitchord/ui/replay/year/ReplayYearStories.kt",
    ]:
        up = os.path.join(repo, rel)
        ut = open(up, encoding="utf-8").read().replace('"BitChord"', '"Karan Music"')
        open(up, "w", encoding="utf-8").write(ut)


def patch_telegram_and_settings(repo: str):
    scripts_dir = os.path.dirname(os.path.abspath(__file__))

    ls_path = os.path.join(repo, "app", "src", "main", "java", "com", "music", "bitchord", "data", "stats", "ListeningStats.kt")
    ls = open(ls_path, encoding="utf-8").read()
    if "dailySnapshot" not in ls:
        t_ls = "        merged.toSummary(period, today).also {\n            cached = Cached(period, version, facts, today, it)\n        }\n    }"
        assert t_ls in ls, "ListeningStats summary end not found"
        if "val title: String" in ls:
            title_expr = "entry.title"
            artist_expr = 'entry.artist.ifBlank { "Unknown" }'
        else:
            title_expr = "entry.song.title"
            artist_expr = 'entry.song.artists.joinToString(", ") { it.name }.ifBlank { "Unknown" }'
        ls = ls.replace(
            t_ls,
            t_ls
            + f"""

    suspend fun dailySnapshot(date: LocalDate = LocalDate.now()): DailyListeningSnapshot =
        withContext(Dispatchers.IO) {{
            flushAndAwait()
            val bucket = read(YearMonth.from(date).toString())
                ?: return@withContext DailyListeningSnapshot(date, 0L, emptyList())
            val dateKey = date.toString()
            val tracks = bucket.tracks.mapNotNull {{ entry ->
                val day = entry.days[dateKey] ?: return@mapNotNull null
                if (day.ms <= 0L && day.plays <= 0) return@mapNotNull null
                DailyTrackSummary(
                    title = {title_expr},
                    artist = {artist_expr},
                    ms = day.ms,
                    plays = day.plays,
                )
            }}.sortedByDescending {{ it.ms }}
            val dayTotalMs = bucket.days[date.dayOfMonth] ?: tracks.sumOf {{ it.ms }}
            DailyListeningSnapshot(date = date, totalMs = dayTotalMs, tracks = tracks)
        }}""",
            1,
        ) + """

data class DailyTrackSummary(val title: String, val artist: String, val ms: Long, val plays: Int)
data class DailyListeningSnapshot(val date: LocalDate, val totalMs: Long, val tracks: List<DailyTrackSummary>)
"""
        open(ls_path, "w", encoding="utf-8").write(ls)

    as_path = os.path.join(repo, "app", "src", "main", "java", "com", "music", "bitchord", "data", "settings", "AppSettings.kt")
    as_txt = open(as_path, encoding="utf-8").read()
    if "telegramSummaryEnabled" not in as_txt:
        t_flow = "    val loudnessOffOnSpeaker = MutableStateFlow(true)"
        assert t_flow in as_txt, "loudnessOffOnSpeaker not found in AppSettings"
        as_txt = as_txt.replace(
            t_flow,
            t_flow
            + '\n    val telegramSummaryEnabled = MutableStateFlow(false)\n    val telegramBotToken = MutableStateFlow("")\n    val telegramChatId = MutableStateFlow("")\n    val telegramLastSentDate = MutableStateFlow("")',
            1,
        )
        t_read = "        updateEffectiveSpotifyCanvasSettings()"
        assert t_read in as_txt, "updateEffectiveSpotifyCanvasSettings not found in AppSettings"
        as_txt = as_txt.replace(
            t_read,
            t_read
            + '\n        telegramSummaryEnabled.value = prefs.getBoolean(KEY_TELEGRAM_SUMMARY_ENABLED, false)\n        telegramBotToken.value = secret(KEY_TELEGRAM_BOT_TOKEN)\n        telegramChatId.value = prefs.getString(KEY_TELEGRAM_CHAT_ID, "").orEmpty()\n        telegramLastSentDate.value = prefs.getString(KEY_TELEGRAM_LAST_SENT_DATE, "").orEmpty()',
            1,
        )
        t_set = "    fun setCrossfadeSeconds(value: Int) {"
        assert t_set in as_txt, "setCrossfadeSeconds not found in AppSettings"
        as_txt = as_txt.replace(
            t_set,
            """    fun setTelegramSummaryEnabled(value: Boolean) {
        telegramSummaryEnabled.value = value
        prefs.edit().putBoolean(KEY_TELEGRAM_SUMMARY_ENABLED, value).apply()
    }
    fun setTelegramBotToken(value: String) {
        val trimmed = value.trim()
        telegramBotToken.value = trimmed
        putSecret(KEY_TELEGRAM_BOT_TOKEN, trimmed)
    }
    fun setTelegramChatId(value: String) {
        val trimmed = value.trim()
        telegramChatId.value = trimmed
        prefs.edit().putString(KEY_TELEGRAM_CHAT_ID, trimmed).apply()
    }
    fun setTelegramLastSentDate(value: String) {
        telegramLastSentDate.value = value
        prefs.edit().putString(KEY_TELEGRAM_LAST_SENT_DATE, value).apply()
    }
""" + t_set,
            1,
        )
        t_key = '    private const val KEY_LAST_VERSION_CODE = "last_version_code"'
        assert t_key in as_txt, "KEY_LAST_VERSION_CODE not found in AppSettings"
        as_txt = as_txt.replace(
            t_key,
            t_key
            + '\n    private const val KEY_TELEGRAM_SUMMARY_ENABLED = "telegram_summary_enabled"\n    private const val KEY_TELEGRAM_BOT_TOKEN = "telegram_bot_token"\n    private const val KEY_TELEGRAM_CHAT_ID = "telegram_chat_id"\n    private const val KEY_TELEGRAM_LAST_SENT_DATE = "telegram_last_sent_date"',
            1,
        )
        open(as_path, "w", encoding="utf-8").write(as_txt)

    shutil.copy2(
        os.path.join(scripts_dir, "TelegramSummaryWorker.kt"),
        os.path.join(repo, "app", "src", "main", "java", "com", "music", "bitchord", "data", "stats", "TelegramSummaryWorker.kt"),
    )

    bp = os.path.join(repo, "app", "src", "main", "java", "com", "music", "bitchord", "BitChordApplication.kt")
    bt = open(bp, encoding="utf-8").read()
    if "TelegramSummaryWorker" not in bt:
        assert "ListeningStats.init(this)" in bt, "ListeningStats.init not found in BitChordApplication"
        bt = bt.replace(
            "import com.music.bitchord.data.stats.ListeningStats",
            "import com.music.bitchord.data.stats.ListeningStats\nimport com.music.bitchord.data.stats.TelegramSummaryWorker",
            1,
        ).replace(
            "        ListeningStats.init(this)",
            "        ListeningStats.init(this)\n        if (AppSettings.telegramSummaryEnabled.value) TelegramSummaryWorker.schedule(this)",
            1,
        )
        open(bp, "w", encoding="utf-8").write(bt)

    ss = os.path.join(repo, "app", "src", "main", "java", "com", "music", "bitchord", "ui", "screens", "SettingsSheet.kt")
    sst = open(ss, encoding="utf-8").read()
    old_colophon = '        if (section == null && searchQuery.isBlank()) {\n        Text(\n            text = buildAnnotatedString {\n                append("bitchord $version  ")'
    assert old_colophon in sst, "SettingsSheet colophon anchor not found"
    start = sst.index(old_colophon)
    end = sst.index("        }\n    }", start) + len("        }")
    new_colophon = '''        if (section == null && searchQuery.isBlank()) {
        Text(
            text = buildAnnotatedString {
                append("Karan Music $version")
                append("\\nCustom Live Alert Edition · Made for Karan")
            },
            style = MaterialTheme.typography.labelSmall,
            color = MaterialTheme.colorScheme.onSurfaceVariant,
            textAlign = TextAlign.Center,
            modifier = Modifier
                .fillMaxWidth()
                .padding(top = 24.dp, bottom = 8.dp),
        )
        }'''
    sst = sst[:start] + new_colophon + sst[end:]

    if "showTelegramSummaryDialog" not in sst:
        sst = sst.replace(
            "import com.music.bitchord.data.settings.AppSettings",
            "import com.music.bitchord.data.settings.AppSettings\nimport com.music.bitchord.data.stats.TelegramSummaryWorker",
            1,
        )
        state_anchor = "    var confirmImport by remember { mutableStateOf(false) }"
        assert state_anchor in sst, "confirmImport state anchor not found in SettingsSheet.kt"
        sst = sst.replace(
            state_anchor,
            state_anchor + "\n    var showTelegramSummaryDialog by remember { mutableStateOf(false) }",
            1,
        )
        row_a = '            val driveBackupTitle = stringResource(R.string.drive_backup_title)\n            row(driveBackupTitle, "backup", "restore", "google", "drive", "cloud") {\n                DriveBackupSettingsRow(title = driveBackupTitle, onClick = onDriveBackup)\n            }'
        assert row_a in sst, "DriveBackupSettingsRow anchor not found in SettingsSheet.kt"
        sst = sst.replace(
            row_a,
            row_a
            + '''
            val telegramSummaryTitle = stringResource(R.string.telegram_summary_title)
            row(telegramSummaryTitle, "telegram", "bot", "summary", "daily", "runtime") {
                val tgEnabled by AppSettings.telegramSummaryEnabled.collectAsStateWithLifecycle()
                val tgLastSent by AppSettings.telegramLastSentDate.collectAsStateWithLifecycle()
                SettingsRow(
                    icon = SfIcons.Share,
                    title = telegramSummaryTitle,
                    subtitle = when {
                        tgEnabled && tgLastSent.isNotBlank() -> "Enabled · Last sent $tgLastSent"
                        tgEnabled -> "Enabled (runs daily)"
                        else -> stringResource(R.string.telegram_summary_subtitle)
                    },
                    onClick = { showTelegramSummaryDialog = true },
                )
            }''',
            1,
        )
        sst = sst.replace(
            "    // Everything in the Cached songs folder goes with it, so say so first.",
            "    if (showTelegramSummaryDialog) {\n        TelegramSummaryDialog(onDismiss = { showTelegramSummaryDialog = false })\n    }\n\n    // Everything in the Cached songs folder goes with it, so say so first.",
            1,
        )
        sst = sst.rstrip() + '''

@Composable
private fun TelegramSummaryDialog(onDismiss: () -> Unit) {
    val context = LocalContext.current
    val scope = rememberCoroutineScope()
    val enabled by AppSettings.telegramSummaryEnabled.collectAsStateWithLifecycle()
    val savedToken by AppSettings.telegramBotToken.collectAsStateWithLifecycle()
    val savedChatId by AppSettings.telegramChatId.collectAsStateWithLifecycle()
    val lastSent by AppSettings.telegramLastSentDate.collectAsStateWithLifecycle()
    var tokenInput by remember(savedToken) { mutableStateOf(savedToken) }
    var chatIdInput by remember(savedChatId) { mutableStateOf(savedChatId) }
    var sending by remember { mutableStateOf(false) }
    var statusMessage by remember { mutableStateOf<String?>(null) }
    AlertDialog(
        onDismissRequest = onDismiss,
        title = { Text(stringResource(R.string.telegram_summary_title)) },
        text = {
            Column(verticalArrangement = Arrangement.spacedBy(10.dp)) {
                Text(stringResource(R.string.telegram_summary_description), style = MaterialTheme.typography.bodySmall, color = MaterialTheme.colorScheme.onSurfaceVariant)
                Row(modifier = Modifier.fillMaxWidth(), verticalAlignment = Alignment.CenterVertically, horizontalArrangement = Arrangement.SpaceBetween) {
                    Text("Enable daily summary", style = MaterialTheme.typography.bodyMedium)
                    IosSwitch(checked = enabled, onCheckedChange = { checked ->
                        AppSettings.setTelegramBotToken(tokenInput)
                        AppSettings.setTelegramChatId(chatIdInput)
                        AppSettings.setTelegramSummaryEnabled(checked)
                        if (checked) TelegramSummaryWorker.schedule(context) else TelegramSummaryWorker.cancel(context)
                    })
                }
                OutlinedTextField(value = tokenInput, onValueChange = { tokenInput = it }, label = { Text(stringResource(R.string.telegram_bot_token)) }, singleLine = true, modifier = Modifier.fillMaxWidth())
                OutlinedTextField(value = chatIdInput, onValueChange = { chatIdInput = it }, label = { Text(stringResource(R.string.telegram_chat_id)) }, singleLine = true, modifier = Modifier.fillMaxWidth())
                if (lastSent.isNotBlank()) Text("Last sent: $lastSent", style = MaterialTheme.typography.labelSmall, color = MaterialTheme.colorScheme.onSurfaceVariant)
                statusMessage?.let { Text(it, style = MaterialTheme.typography.labelSmall, color = MaterialTheme.colorScheme.primary) }
                TextButton(
                    onClick = {
                        if (sending) return@TextButton
                        sending = true
                        statusMessage = "Sending..."
                        AppSettings.setTelegramBotToken(tokenInput)
                        AppSettings.setTelegramChatId(chatIdInput)
                        scope.launch {
                            statusMessage = TelegramSummaryWorker.sendNow(context).fold(onSuccess = { it }, onFailure = { it.message ?: "Failed to send" })
                            sending = false
                        }
                    },
                    enabled = !sending,
                    modifier = Modifier.fillMaxWidth(),
                ) { Text(stringResource(R.string.telegram_send_now)) }
            }
        },
        confirmButton = {
            TextButton(onClick = {
                AppSettings.setTelegramBotToken(tokenInput)
                AppSettings.setTelegramChatId(chatIdInput)
                if (enabled) TelegramSummaryWorker.schedule(context)
                onDismiss()
            }) { Text(stringResource(R.string.save)) }
        },
        dismissButton = { TextButton(onClick = onDismiss) { Text(stringResource(R.string.close)) } },
    )
}
'''
    assert sst.count("showTelegramSummaryDialog") >= 4, "Telegram dialog wiring incomplete in SettingsSheet.kt"
    open(ss, "w", encoding="utf-8").write(sst)


def main():
    if len(sys.argv) < 2:
        print("Usage: apply_karan_patches.py <repo_dir>")
        sys.exit(1)
    repo = os.path.abspath(sys.argv[1])
    patch_gradle_and_flavor(repo)
    patch_update_checker(repo)
    patch_branding_and_icons(repo)
    patch_telegram_and_settings(repo)
    print("All Karan Music patches applied successfully!")


if __name__ == "__main__":
    main()
