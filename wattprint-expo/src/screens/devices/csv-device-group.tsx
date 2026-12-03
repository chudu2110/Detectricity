import { useQuery } from '@tanstack/react-query';
import { useRouter } from 'expo-router';
import { useTranslation } from 'react-i18next';
import { View } from 'react-native';

import { AppIcon } from '@/components/app-icon';
import { Page, QueryContent, Surface } from '@/components/app-ui';
import { DeviceIllustration } from '@/components/illustrated-icon';
import { EmptyState } from '@/components/states/empty-state';
import { TactilePressable } from '@/components/tactile-pressable';
import { Text } from '@/components/ui/text';
import { sourcesQuery } from '@/features/data-sources/queries';
import { BackButton } from '@/screens/dashboard-parts';
import { csvDeviceGroup, csvDeviceType, csvUsage } from './csv-device';

export function CsvDeviceGroupScreen({ name }: { name: string }) {
  const { t } = useTranslation();
  const router = useRouter();
  const sources = useQuery(sourcesQuery());
  return (
    <QueryContent query={sources}>
      {(items) => {
        const children = items.filter(
          (source) => source.kind === 'csv' && csvDeviceGroup(source.name) === name,
        );
        return (
          <Page title={name} action={<BackButton />}>
            {children.length === 0 ? (
              <EmptyState className="flex-none" title={t('dataSources.csvMissing')} />
            ) : (
              <Surface className="gap-4">
                <Text className="text-foreground text-lg font-semibold">
                  {t('dataSources.groupMembers')}
                </Text>
                {children.map((source) => (
                  <TactilePressable
                    key={source.id}
                    accessibilityRole="button"
                    onPress={() =>
                      router.push({
                        pathname: '/(app)/(devices)/csv/[id]',
                        params: { id: source.id },
                      })
                    }
                    className="border-border min-h-20 flex-row items-center gap-3 border-b pb-3"
                  >
                    <DeviceIllustration type={csvDeviceType(source.name)} size={48} />
                    <View className="flex-1 gap-1">
                      <Text className="text-foreground font-semibold">{source.name}</Text>
                      {source.room && (
                        <Text className="text-muted-foreground text-sm">{source.room}</Text>
                      )}
                      <Text className="text-primary-strong text-sm">
                        {t('dataSources.total', { value: csvUsage(source).month })}
                      </Text>
                    </View>
                    <AppIcon name="chevron" className="text-muted-foreground" size={14} />
                  </TactilePressable>
                ))}
              </Surface>
            )}
          </Page>
        );
      }}
    </QueryContent>
  );
}
