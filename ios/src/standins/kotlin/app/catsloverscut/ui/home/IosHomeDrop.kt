package app.catsloverscut.ui.home

import androidx.compose.ui.Modifier
import app.catsloverscut.platform.Uri

internal fun homeFileDropTarget(enabled: Boolean, onHover: (Boolean) -> Unit, onFiles: suspend (List<Uri>) -> Unit): Modifier = Modifier
