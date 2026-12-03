package com.riccardopinato.appfactory.releasekit

import androidx.compose.foundation.layout.Arrangement
import androidx.compose.foundation.layout.Column
import androidx.compose.foundation.layout.fillMaxWidth
import androidx.compose.foundation.layout.padding
import androidx.compose.foundation.text.selection.SelectionContainer
import androidx.compose.material3.AlertDialog
import androidx.compose.material3.Card
import androidx.compose.material3.MaterialTheme
import androidx.compose.material3.Text
import androidx.compose.material3.TextButton
import androidx.compose.runtime.Composable
import androidx.compose.runtime.getValue
import androidx.compose.runtime.mutableStateOf
import androidx.compose.runtime.remember
import androidx.compose.runtime.setValue
import androidx.compose.ui.Modifier
import androidx.compose.ui.unit.dp

/**
 * Reference-only Compose access pattern. The product owns its wording and style.
 * A technical overview must never be labelled as a verified Privacy Policy.
 * No SDK, browser Intent or privacy provider is started here.
 */
data class FactoryLegalAccessCopy(
    val title: String,
    val summary: String,
    val details: String,
    val provisionalNotice: String,
    val supportTitle: String,
    val supportWarning: String,
    val closeLabel: String,
    val openLabel: String,
)

@Composable
fun FactoryLegalAccessSection(
    copy: FactoryLegalAccessCopy,
    supportUrl: String?,
    onOpenSupportSafely: (() -> Unit)? = null,
    modifier: Modifier = Modifier,
) {
    var showOverview by remember { mutableStateOf(false) }
    Card(modifier = modifier.fillMaxWidth()) {
        Column(
            modifier = Modifier.padding(16.dp),
            verticalArrangement = Arrangement.spacedBy(8.dp),
        ) {
            Text(copy.title, style = MaterialTheme.typography.titleMedium)
            Text(copy.summary, style = MaterialTheme.typography.bodyMedium)
            TextButton(onClick = { showOverview = true }) { Text(copy.openLabel) }
            if (!supportUrl.isNullOrBlank()) {
                Text(copy.supportTitle, style = MaterialTheme.typography.titleSmall)
                Text(copy.supportWarning, style = MaterialTheme.typography.bodySmall)
                if (onOpenSupportSafely != null) {
                    TextButton(onClick = onOpenSupportSafely) { Text(copy.supportTitle) }
                } else {
                    SelectionContainer { Text(supportUrl) }
                }
            }
        }
    }

    if (showOverview) {
        AlertDialog(
            onDismissRequest = { showOverview = false },
            title = { Text(copy.title) },
            text = {
                Column(verticalArrangement = Arrangement.spacedBy(10.dp)) {
                    Text(copy.details)
                    Text(copy.provisionalNotice, style = MaterialTheme.typography.bodySmall)
                }
            },
            confirmButton = {
                TextButton(onClick = { showOverview = false }) {
                    Text(copy.closeLabel)
                }
            },
        )
    }
}
