import { useQuery } from '@tanstack/react-query';
import { useTranslation } from 'react-i18next';

import { Page, QueryContent, Surface } from '@/components/app-ui';
import { DeviceIllustration } from '@/components/illustrated-icon';
import { EmptyState } from '@/components/states/empty-state';
import { Text } from '@/components/ui/text';
import { sourcesQuery } from '@/features/data-sources/queries';
import { BackButton } from '@/screens/dashboard-parts';
import { csvDeviceType, csvUsage } from './csv-device';

export function CsvDeviceDetailScreen({ id }: { id: string }) {
  const { t, i18n } = useTranslation();
  const sources = useQuery(sourcesQuery());

  return (
    <QueryContent query={sources}>
      {(items) => {
        const source = items.find((item) => item.id === id && item.kind === 'csv');
        if (!source) {
          return (
            <Page title={t('tabs.devices')} action={<BackButton />}>
              <EmptyState className="flex-none" title={t('dataSources.csvMissing')} />
            </Page>
          );
        }
        const usage = csvUsage(source);
        return (
          <Page title={source.name} eyebrow={source.room ?? undefined} action={<BackButton />}>
            <Surface className="gap-4">
              <DeviceIllustration type={csvDeviceType(source.name)} size={72} />
              <Text className="text-foreground text-lg font-semibold">
                {source.consumed_kwh === null
                  ? t('dataSources.noPlugReadings')
                  : t('dataSources.total', { value: source.consumed_kwh })}
              </Text>
              <Text className="text-muted-foreground text-sm">
                {t('dataSources.csvUsageBasis', { date: usage.last ?? '' })}
              </Text>
              <Text className="text-foreground">
                {t('dataSources.csvDayUsage', { value: usage.day })}
              </Text>
              <Text className="text-foreground">
                {t('dataSources.csvWeekUsage', { value: usage.week })}
              </Text>
              <Text className="text-foreground">
                {t('dataSources.csvMonthUsage', { value: usage.month })}
              </Text>
              <Text className="text-muted-foreground text-sm">
                {t('dataSources.csvReadings', { count: source.readings })}
              </Text>
              {source.latest_at && (
                <Text className="text-muted-foreground text-sm">
                  {t('dataSources.csvLastReading', {
                    date: new Date(source.latest_at).toLocaleDateString(i18n.language),
                  })}
                </Text>
              )}
            </Surface>
            <Surface className="gap-3">
              <Text className="text-foreground text-lg font-semibold">
                {t('dataSources.csvDailyUsage')}
              </Text>
              {[...source.days]
                .reverse()
                .slice(0, 31)
                .map((day) => (
                  <Text key={day.date} className="text-foreground">
                    {day.date}: {t('energy.kwh', { value: day.kwh })}
                  </Text>
                ))}
            </Surface>
          </Page>
        );
      }}
    </QueryContent>
  );
}
