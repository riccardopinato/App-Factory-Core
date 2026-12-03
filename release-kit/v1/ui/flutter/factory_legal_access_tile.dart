import 'package:flutter/material.dart';
import 'package:flutter/services.dart';

/// Reference-only local access pattern. Product must supply source-checked copy.
/// A technical overview is NOT a published or legally reviewed Privacy Policy.
class FactoryLegalAccessCopy {
  const FactoryLegalAccessCopy({
    required this.title,
    required this.summary,
    required this.details,
    required this.provisionalNotice,
    required this.supportTitle,
    required this.supportWarning,
    required this.openLabel,
    required this.copyLinkLabel,
    required this.copiedLabel,
    required this.closeLabel,
  });

  final String title;
  final String summary;
  final String details;
  final String provisionalNotice;
  final String supportTitle;
  final String supportWarning;
  final String openLabel;
  final String copyLinkLabel;
  final String copiedLabel;
  final String closeLabel;
}

class FactoryLegalAccessTile extends StatelessWidget {
  const FactoryLegalAccessTile({
    super.key,
    required this.copy,
    this.supportUrl,
  });

  final FactoryLegalAccessCopy copy;
  final String? supportUrl;

  @override
  Widget build(BuildContext context) => ListTile(
        leading: const Icon(Icons.policy_outlined),
        title: Text(copy.title),
        subtitle: Text(copy.summary),
        trailing: const Icon(Icons.chevron_right_rounded),
        onTap: () => showDialog<void>(
          context: context,
          builder: (BuildContext dialogContext) => AlertDialog(
            title: Text(copy.title),
            content: SingleChildScrollView(
              child: Column(
                mainAxisSize: MainAxisSize.min,
                crossAxisAlignment: CrossAxisAlignment.start,
                children: <Widget>[
                  Text(copy.details),
                  const SizedBox(height: 10),
                  Text(
                    copy.provisionalNotice,
                    style: Theme.of(dialogContext).textTheme.bodySmall,
                  ),
                  if (supportUrl?.isNotEmpty ?? false) ...<Widget>[
                    const SizedBox(height: 18),
                    Text(
                      copy.supportTitle,
                      style: Theme.of(dialogContext).textTheme.titleMedium,
                    ),
                    Text(copy.supportWarning),
                    const SizedBox(height: 8),
                    SelectableText(supportUrl!),
                    TextButton.icon(
                      onPressed: () async {
                        await Clipboard.setData(
                          ClipboardData(text: supportUrl!),
                        );
                        if (context.mounted) {
                          ScaffoldMessenger.of(context).showSnackBar(
                            SnackBar(content: Text(copy.copiedLabel)),
                          );
                        }
                      },
                      icon: const Icon(Icons.copy_outlined),
                      label: Text(copy.copyLinkLabel),
                    ),
                  ],
                ],
              ),
            ),
            actions: <Widget>[
              TextButton(
                onPressed: () => Navigator.pop(dialogContext),
                child: Text(copy.closeLabel),
              ),
            ],
          ),
        ),
      );
}
