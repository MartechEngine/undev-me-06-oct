import { useQuery } from '@tanstack/react-query';
import { api } from '@/lib/api';

// Dev Status
export const useDevStatus = () => {
  return useQuery({
    queryKey: ['devStatus'],
    queryFn: async () => {
      const resp = await api.devStatus.status();
      return resp.data;
    },
  });
};
