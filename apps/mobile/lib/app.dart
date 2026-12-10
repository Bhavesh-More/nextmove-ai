import 'package:flutter/material.dart';
import 'package:flutter_riverpod/flutter_riverpod.dart';

import 'core/theme/app_theme.dart';
import 'routing/router.dart';

class NextMoveApp extends ConsumerWidget {
  const NextMoveApp({super.key});

  @override
  Widget build(BuildContext context, WidgetRef ref) => MaterialApp.router(
    title: 'NextMove AI',
    debugShowCheckedModeBanner: false,
    theme: AppTheme.light(),
    routerConfig: ref.watch(routerProvider),
  );
}
