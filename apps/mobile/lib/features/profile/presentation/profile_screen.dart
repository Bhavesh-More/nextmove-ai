import 'package:flutter/material.dart';
import 'package:flutter_riverpod/flutter_riverpod.dart';
import 'package:go_router/go_router.dart';

import '../../../core/providers.dart';
import '../../../core/theme/tokens.dart';
import '../../../shared/widgets/state_views.dart';
import '../../../shared/widgets/widgets.dart';
import '../data/profile_models.dart';
import '../data/profile_repository.dart';

final profileProvider = FutureProvider.autoDispose<Profile>(
  (ref) => ref.read(profileRepositoryProvider).profile(),
);
final preferencesProvider = FutureProvider.autoDispose<Preferences>(
  (ref) => ref.read(profileRepositoryProvider).preferences(),
);

List<String> _split(String v) =>
    v.split(',').map((s) => s.trim()).where((s) => s.isNotEmpty).toList();

class ProfileScreen extends ConsumerWidget {
  const ProfileScreen({super.key});

  @override
  Widget build(BuildContext context, WidgetRef ref) {
    final profile = ref.watch(profileProvider);
    final prefs = ref.watch(preferencesProvider);
    return Scaffold(
      appBar: AppBar(
        title: const Text('Profile'),
        actions: [
          TextButton(
            onPressed: () => ref.read(authProvider.notifier).signOut(),
            child: const Text('Sign out'),
          ),
        ],
      ),
      body: profile.when(
        loading: () => const LoadingView(label: 'Loading your profile'),
        error: (e, _) =>
            ErrorView(error: e, onRetry: () => ref.invalidate(profileProvider)),
        data: (p) => prefs.when(
          loading: () => const LoadingView(label: 'Loading your profile'),
          error: (e, _) =>
              _Form(profile: p, prefs: Preferences(), prefsError: e),
          data: (pr) => _Form(profile: p, prefs: pr),
        ),
      ),
    );
  }
}

class _Form extends ConsumerStatefulWidget {
  const _Form({required this.profile, required this.prefs, this.prefsError});
  final Profile profile;
  final Preferences prefs;
  final Object? prefsError;
  @override
  ConsumerState<_Form> createState() => _FormState();
}

const _levels = ['intern', 'entry', 'junior', 'mid', 'senior', 'lead'];
const _modes = [
  ('remote', 'Remote'),
  ('hybrid', 'Hybrid'),
  ('onsite', 'On-site'),
];

class _FormState extends ConsumerState<_Form> {
  late final _headline = TextEditingController(
    text: widget.profile.headline ?? '',
  );
  late final _location = TextEditingController(
    text: widget.profile.location ?? '',
  );
  late final _interests = TextEditingController(
    text: widget.profile.careerInterests.join(', '),
  );
  late final _skills = TextEditingController(
    text: widget.profile.skills.map((s) => s.name).join(', '),
  );
  late String? _level = widget.profile.experienceLevel;

  late final Set<String> _workModes = widget.prefs
      .stringList('work_modes')
      .toSet();
  late final _salary = TextEditingController(
    text: widget.prefs.intValue('salary_min')?.toString() ?? '',
  );
  late final _locations = TextEditingController(
    text: widget.prefs.stringList('preferred_locations').join(', '),
  );
  late final _excluded = TextEditingController(
    text: widget.prefs.stringList('excluded_companies').join(', '),
  );

  String? _profileMsg;
  bool _profileOk = false;
  List<String> _prefMsgs = [];
  bool _saving = false;

  @override
  void dispose() {
    for (final c in [
      _headline,
      _location,
      _interests,
      _skills,
      _salary,
      _locations,
      _excluded,
    ]) {
      c.dispose();
    }
    super.dispose();
  }

  Future<void> _saveProfile() async {
    setState(() {
      _saving = true;
      _profileMsg = null;
    });
    try {
      final base = widget.profile;
      await ref
          .read(profileRepositoryProvider)
          .saveProfile(
            Profile(
              headline: _headline.text.trim(),
              summary: base.summary,
              location: _location.text.trim(),
              experienceLevel: _level,
              careerInterests: _split(_interests.text),
              skills: [for (final n in _split(_skills.text)) Skill(name: n)],
              experience: base.experience,
              education: base.education,
              certifications: base.certifications,
              projects: base.projects,
            ),
          );
      setState(() {
        _profileOk = true;
        _profileMsg = 'Profile saved';
      });
    } catch (e) {
      setState(() {
        _profileOk = false;
        _profileMsg = errorMessage(e);
      });
    } finally {
      if (mounted) setState(() => _saving = false);
    }
  }

  Future<void> _savePrefs() async {
    final prefs = <String, Object?>{
      'work_modes': [
        for (final m in _modes)
          if (_workModes.contains(m.$1)) m.$1,
      ],
      if (_salary.text.trim().isNotEmpty)
        'salary_min': int.tryParse(_salary.text.trim()) ?? _salary.text.trim(),
      if (_split(_locations.text).isNotEmpty)
        'preferred_locations': _split(_locations.text),
      if (_split(_excluded.text).isNotEmpty)
        'excluded_companies': _split(_excluded.text),
    };
    try {
      final results = await ref
          .read(profileRepositoryProvider)
          .savePreferences(prefs);
      final failed = [
        for (final r in results)
          if (!r.applied) '${r.key}: ${r.reason ?? 'not applied'}',
      ];
      setState(
        () => _prefMsgs = failed.isEmpty ? ['Preferences saved'] : failed,
      );
    } catch (e) {
      setState(() => _prefMsgs = [errorMessage(e)]);
    }
  }

  @override
  Widget build(BuildContext context) {
    final p = widget.profile;
    final inferred = widget.prefs.inferredKeys;
    final theme = Theme.of(context).textTheme;
    Widget gap() => const SizedBox(height: Tokens.s2);
    return ListView(
      padding: const EdgeInsets.all(Tokens.pagePadding),
      children: [
        Text('About you', style: theme.headlineSmall),
        gap(),
        TextFormField(
          controller: _headline,
          decoration: const InputDecoration(labelText: 'Headline'),
        ),
        gap(),
        TextFormField(
          controller: _location,
          decoration: const InputDecoration(labelText: 'Location'),
        ),
        gap(),
        DropdownButtonFormField<String?>(
          initialValue: _level,
          decoration: const InputDecoration(labelText: 'Experience level'),
          items: [
            const DropdownMenuItem(value: null, child: Text('Not set')),
            for (final l in _levels)
              DropdownMenuItem(
                value: l,
                child: Text(l[0].toUpperCase() + l.substring(1)),
              ),
          ],
          onChanged: (v) => setState(() => _level = v),
        ),
        gap(),
        TextFormField(
          controller: _interests,
          decoration: const InputDecoration(
            labelText: 'Career interests',
            helperText: 'Comma separated',
          ),
        ),
        gap(),
        TextFormField(
          controller: _skills,
          decoration: const InputDecoration(
            labelText: 'Skills',
            helperText: 'Comma separated. Only list skills you can back up.',
          ),
        ),
        gap(),
        PrimaryButton(
          label: 'Save profile',
          loading: _saving,
          onPressed: _saveProfile,
        ),
        if (_profileMsg != null)
          Padding(
            padding: const EdgeInsets.only(top: 8),
            child: Text(
              _profileMsg!,
              style: TextStyle(
                color: _profileOk ? Tokens.forestInk : Tokens.terracotta,
              ),
            ),
          ),
        const SectionTitle('From your resume'),
        for (final e in p.experience)
          Text(
            '${e.title} · ${e.company}${e.dates != null ? ' (${e.dates})' : ''}',
          ),
        for (final e in p.education) Text('${e.degree} · ${e.institution}'),
        if (p.experience.isEmpty && p.education.isEmpty)
          const Text(
            'Nothing yet. Upload a resume to fill this in automatically.',
          ),
        const SizedBox(height: 8),
        OutlineActionButton(
          label: 'Manage resumes',
          onPressed: () => context.push('/resume'),
        ),
        const SizedBox(height: Tokens.s3),
        StickyCard(
          tone: CardTone.teal,
          child: Column(
            crossAxisAlignment: CrossAxisAlignment.start,
            children: [
              Text('Career preferences', style: theme.headlineSmall),
              if (widget.prefsError != null)
                ErrorView(
                  error: widget.prefsError!,
                  onRetry: () => ref.invalidate(preferencesProvider),
                ),
              const SizedBox(height: 8),
              Text('Work arrangement', style: theme.labelMedium),
              Wrap(
                spacing: 8,
                children: [
                  for (final m in _modes)
                    FilterChip(
                      label: Text(m.$2),
                      selected: _workModes.contains(m.$1),
                      onSelected: (v) => setState(
                        () =>
                            v ? _workModes.add(m.$1) : _workModes.remove(m.$1),
                      ),
                    ),
                ],
              ),
              gap(),
              TextFormField(
                controller: _salary,
                keyboardType: TextInputType.number,
                decoration: const InputDecoration(labelText: 'Minimum salary'),
              ),
              gap(),
              TextFormField(
                controller: _locations,
                decoration: const InputDecoration(
                  labelText: 'Preferred locations',
                  helperText: 'Comma separated',
                ),
              ),
              gap(),
              TextFormField(
                controller: _excluded,
                decoration: const InputDecoration(
                  labelText: 'Excluded companies',
                  helperText:
                      'Dealbreakers: these never appear as recommendations',
                ),
              ),
              if (inferred.isNotEmpty)
                Padding(
                  padding: const EdgeInsets.only(top: 8),
                  child: Text(
                    'Inferred by the agent (not confirmed by you): ${inferred.join(', ')}. Saving this form confirms what you see here.',
                    style: theme.labelSmall,
                  ),
                ),
              gap(),
              PrimaryButton(label: 'Save preferences', onPressed: _savePrefs),
              for (final m in _prefMsgs)
                Padding(padding: const EdgeInsets.only(top: 8), child: Text(m)),
            ],
          ),
        ),
        const SizedBox(height: Tokens.s4),
      ],
    );
  }
}
