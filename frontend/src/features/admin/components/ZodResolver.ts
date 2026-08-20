import { z } from 'zod';
import { FieldErrors, Resolver } from 'react-hook-form';

export function zodResolver<T extends z.ZodType<any, any, any>>(schema: T): Resolver<z.infer<T>> {
  return async (values) => {
    const result = schema.safeParse(values);
    if (result.success) {
      return { values: result.data, errors: {} };
    }

    const errors: FieldErrors<z.infer<T>> = {};
    for (const issue of result.error.issues) {
      const path = issue.path.join('.') as keyof FieldErrors<z.infer<T>>;
      if (path && !errors[path]) {
        (errors as any)[path] = {
          type: issue.code,
          message: issue.message,
        };
      }
    }

    return { values: {}, errors };
  };
}
