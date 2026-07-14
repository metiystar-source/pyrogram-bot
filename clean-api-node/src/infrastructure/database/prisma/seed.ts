/**
 * seed.ts
 *
 * Database seeding script.
 *
 * Purpose:
 * - Populates the database with initial/default data
 * - Creates an admin user for first-time setup
 * - Safe to run multiple times (idempotent)
 *
 * Usage:
 *   npm run seed
 */

import { PrismaClient, UserRole } from '@prisma/client';
import * as bcrypt from 'bcrypt';

const prisma = new PrismaClient();

async function main() {
  console.log('🌱 Seeding database...');

  // Create admin user
  const adminEmail = 'admin@example.com';
  const adminPassword = 'Admin@12345';
  const saltRounds = 12;
  const passwordHash = await bcrypt.hash(adminPassword, saltRounds);

  const admin = await prisma.user.upsert({
    where: { email: adminEmail },
    update: {},
    create: {
      email: adminEmail,
      passwordHash,
      name: 'System Admin',
      role: UserRole.ADMIN,
      isActive: true
    }
  });

  console.log('✅ Admin user created:', {
    id: admin.id,
    email: admin.email,
    role: admin.role
  });

  console.log('✅ Seeding complete.');
}

main()
  .catch((e) => {
    console.error('❌ Seeding failed:', e);
    process.exit(1);
  })
  .finally(async () => {
    await prisma.$disconnect();
  });
