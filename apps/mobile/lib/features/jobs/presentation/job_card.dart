import 'package:flutter/material.dart';

import '../../../shared/widgets/widgets.dart';
import '../data/job_models.dart';

const employmentLabels = {
  'full_time': 'Full-time',
  'part_time': 'Part-time',
  'contract': 'Contract',
  'internship': 'Internship',
  'temporary': 'Temporary',
  'unknown': 'Type not listed',
};

class JobCard extends StatelessWidget {
  const JobCard({
    super.key,
    required this.job,
    required this.saved,
    required this.busy,
    required this.onToggleSave,
    required this.onTap,
  });
  final JobListItem job;
  final bool saved;
  final bool busy;
  final VoidCallback onToggleSave;
  final VoidCallback onTap;

  @override
  Widget build(BuildContext context) {
    final theme = Theme.of(context).textTheme;
    return StickyCard(
      onTap: onTap,
      child: Column(
        crossAxisAlignment: CrossAxisAlignment.start,
        children: [
          Text(job.title, style: theme.titleLarge),
          const SizedBox(height: 2),
          Text(
            '${job.company} · ${job.locationRaw ?? 'Location not listed'}',
            style: theme.bodyMedium,
          ),
          const SizedBox(height: 8),
          Text(
            job.snippet,
            maxLines: 3,
            overflow: TextOverflow.ellipsis,
            style: theme.bodyMedium,
          ),
          const SizedBox(height: 12),
          Wrap(
            spacing: 8,
            runSpacing: 8,
            children: [
              if (job.isDemo)
                const TagPill(
                  'demo listing',
                  tone: CardTone.yellow,
                  mono: true,
                ),
              TagPill(
                employmentLabels[job.employmentType] ?? job.employmentType,
                tone: CardTone.mint,
              ),
              if (job.workMode != 'unknown')
                TagPill(job.workMode, tone: CardTone.teal),
              for (final s in job.requiredSkills.take(4))
                TagPill(s, mono: true),
            ],
          ),
          const SizedBox(height: 12),
          if (job.excluded)
            Text(
              'Excluded by your preferences',
              style: theme.titleSmall?.copyWith(color: const Color(0xFFCB5521)),
            )
          else if (job.matchScore != null)
            ScoreBar(
              label: 'Match score',
              value: job.matchScore!,
              emphasis: true,
            ),
          const SizedBox(height: 8),
          Align(
            alignment: Alignment.centerRight,
            child: OutlineActionButton(
              label: saved ? 'Saved' : 'Save job',
              pressed: saved,
              loading: busy,
              onPressed: onToggleSave,
            ),
          ),
        ],
      ),
    );
  }
}
