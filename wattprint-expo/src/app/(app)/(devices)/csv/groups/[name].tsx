import { useLocalSearchParams } from 'expo-router';

import { CsvDeviceGroupScreen } from '@/screens/devices/csv-device-group';

export default function CsvGroupRoute() {
  const { name } = useLocalSearchParams<{ name: string }>();
  return <CsvDeviceGroupScreen name={name} />;
}
