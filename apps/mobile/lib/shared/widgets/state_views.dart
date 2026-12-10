import 'package:flutter/material.dart';

import '../../core/network/api_client.dart';
import '../../core/theme/tokens.dart';

/// API errors carry safe user-facing text; anything else gets a generic line (no internals).
String errorMessage(Object error) => error is ApiException
    ? error.message
    : 'Something went wrong. Please try again.';

class LoadingView extends StatelessWidget {
  const LoadingView({super.key, this.label = 'Loading'});
  final String label;
  @override
  Widget build(BuildContext context) => Padding(
    padding: const EdgeInsets.all(Tokens.s5),
    child: Center(
      child: Column(
        mainAxisSize: MainAxisSize.min,
        children: [
          const CircularProgressIndicator(),
          const SizedBox(height: 16),
          Text('$label…'),
        ],
      ),
    ),
  );
}

class EmptyView extends StatelessWidget {
  const EmptyView({super.key, required this.title, this.hint, this.action});
  final String title;
  final String? hint;
  final Widget? action;
  @override
  Widget build(BuildContext context) => Padding(
    padding: const EdgeInsets.all(Tokens.s2),
    child: Container(
      width: double.infinity,
      padding: const EdgeInsets.all(Tokens.s4),
      decoration: BoxDecoration(
        border: Border.all(color: Tokens.pencilGray),
        borderRadius: BorderRadius.circular(Tokens.radiusCard),
      ),
      child: Column(
        children: [
          Text(
            title,
            style: Theme.of(context).textTheme.titleMedium,
            textAlign: TextAlign.center,
          ),
          if (hint != null) ...[
            const SizedBox(height: 8),
            Text(hint!, textAlign: TextAlign.center),
          ],
          if (action != null) ...[const SizedBox(height: 16), action!],
        ],
      ),
    ),
  );
}

class ErrorView extends StatelessWidget {
  const ErrorView({super.key, required this.error, this.onRetry});
  final Object error;
  final VoidCallback? onRetry;
  @override
  Widget build(BuildContext context) => Padding(
    padding: const EdgeInsets.all(Tokens.s2),
    child: Container(
      width: double.infinity,
      padding: const EdgeInsets.all(Tokens.s3),
      decoration: BoxDecoration(
        border: Border.all(color: Tokens.terracotta),
        borderRadius: BorderRadius.circular(Tokens.radiusCard),
      ),
      child: Column(
        crossAxisAlignment: CrossAxisAlignment.start,
        children: [
          Text(
            "We couldn't load this",
            style: Theme.of(
              context,
            ).textTheme.titleSmall?.copyWith(color: Tokens.terracotta),
          ),
          const SizedBox(height: 4),
          Text(errorMessage(error)),
          if (onRetry != null) ...[
            const SizedBox(height: 12),
            OutlinedButton(onPressed: onRetry, child: const Text('Try again')),
          ],
        ],
      ),
    ),
  );
}
