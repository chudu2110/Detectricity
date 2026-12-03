import { useLocalSearchParams } from 'expo-router';

import { CsvDeviceDetailScreen } from '@/screens/devices/csv-device-detail';

export default function CsvDeviceRoute() {
  const { id } = useLocalSearchParams<{ id: string }>();
  return <CsvDeviceDetailScreen id={id} />;
}
