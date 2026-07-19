import { initializeApp, getApps, getApp } from 'firebase/app';
import { getFirestore, doc, setDoc, getDoc, collection, getDocs } from 'firebase/firestore';
import firebaseConfig from '../../firebase-applet-config.json';
import { Product } from '../types';

let firebaseApp;
let firestoreDb: any = null;

try {
  if (firebaseConfig && firebaseConfig.projectId && firebaseConfig.projectId !== '') {
    if (getApps().length === 0) {
      firebaseApp = initializeApp(firebaseConfig);
    } else {
      firebaseApp = getApp();
    }
    // Initialize Firestore database
    firestoreDb = getFirestore(firebaseApp);
    console.log('[Firebase Sync] Client SDK successfully initialized for project:', firebaseConfig.projectId);
  } else {
    console.warn('[Firebase Sync] Firebase configuration is incomplete. Skipping Firestore Sync initialization.');
  }
} catch (error) {
  console.error('[Firebase Sync] Failed to initialize Firebase SDK:', error);
}

export const db = firestoreDb;

/**
 * Synchronize all local products, FAQs, and store settings to Firebase Firestore.
 */
export async function syncAllToFirebase(products: Product[]) {
  if (!db) {
    console.warn('[Firebase Sync] Sync aborted: Firestore client is not initialized.');
    return;
  }

  try {
    console.log('[Firebase Sync] Starting automatic database synchronization with Firestore...');

    // 1. Synchronize Products
    for (const p of products) {
      const pAny = p as any;
      const productRef = doc(db, 'products', p.id);
      
      const formattedSpecs = p.specifications && typeof p.specifications === 'object' 
        ? Object.entries(p.specifications).map(([k, v]) => `${k}: ${v}`).join(', ') 
        : 'Premium tactical specifications';

      const formattedTags = Array.isArray(p.tags) 
        ? p.tags.join(', ') 
        : `${p.name.toLowerCase()}, ${p.category.toLowerCase()}`;

      await setDoc(productRef, {
        id: p.id,
        name: p.name,
        category: p.category,
        brand: p.brand || 'OGhaitong',
        price: Number(p.price),
        discount_price: p.compare_at_price ? Number(p.compare_at_price) : null,
        stock: Number(p.stock),
        rating: pAny.rating || 4.8,
        reviews_count: pAny.reviews_count || 12,
        description: p.description || '',
        specifications: formattedSpecs,
        features: pAny.features || 'Advanced ergonomic design',
        tags: formattedTags,
        image_url: p.image_url || '',
        created_at: p.created_at || new Date().toISOString(),
        updated_at: new Date().toISOString()
      }, { merge: true });
    }
    console.log(`[Firebase Sync] Synchronized ${products.length} products to Firestore.`);

    // 2. Synchronize FAQs
    const defaultFaqs = [
      { id: 'faq-1', question: 'What is the shipping speed?', answer: 'We offer free standard global shipping on premium items (3-5 business days).', category: 'shipping' },
      { id: 'faq-2', question: 'How do returns and refunds work?', answer: 'We support a 30-day hassle-free return window for unused products in original packaging. Email support@oghaitong.com.', category: 'returns' },
      { id: 'faq-3', question: 'What is the product warranty?', answer: 'All OGhaitong gear comes with a 1-year limited hardware warranty.', category: 'warranty' },
      { id: 'faq-4', question: 'Are there any active promo codes?', answer: 'Use code OGGAMER10 for 10% off purchases over ₹1,000, or WELCOME10 for 10% off your first order.', category: 'payments' },
      { id: 'faq-5', question: 'How do I update my delivery address?', answer: 'Addresses can be updated within 2 hours of order placement, prior to the status changing to Shipped.', category: 'general' }
    ];
    for (const faq of defaultFaqs) {
      await setDoc(doc(db, 'faqs', faq.id), faq, { merge: true });
    }
    console.log(`[Firebase Sync] Synchronized ${defaultFaqs.length} FAQs to Firestore.`);

    // 3. Synchronize Store Policies and Info
    const storeInfo = {
      id: 'default_store',
      store_name: 'OGhaitong',
      support_email: 'support@oghaitong.com',
      support_phone: '+91 98765 43210',
      address: 'OGhaitong Tech Hub, Sector 5, Bengaluru, Karnataka, India',
      shipping_policy: 'Free standard global shipping on premium items (3-5 business days).',
      return_policy: '30-day hassle-free window for unused products in original packaging.',
      warranty_policy: '1-Year limited hardware warranty.',
      promo_codes: 'OGGAMER10 (10% off for purchases over ₹1,000), WELCOME10 (10% off first order)'
    };
    await setDoc(doc(db, 'store_info', storeInfo.id), storeInfo, { merge: true });
    console.log('[Firebase Sync] Synchronized store policies to Firestore.');

    console.log('[Firebase Sync] Full synchronization completed successfully.');
  } catch (error) {
    console.error('[Firebase Sync] Error synchronizing database with Firestore:', error);
  }
}

/**
 * Synchronize a single product update or insertion.
 */
export async function syncSingleProductToFirebase(p: Product) {
  if (!db) return;
  try {
    const pAny = p as any;
    const productRef = doc(db, 'products', p.id);

    const formattedSpecs = p.specifications && typeof p.specifications === 'object' 
      ? Object.entries(p.specifications).map(([k, v]) => `${k}: ${v}`).join(', ') 
      : 'Premium tactical specifications';

    const formattedTags = Array.isArray(p.tags) 
      ? p.tags.join(', ') 
      : `${p.name.toLowerCase()}, ${p.category.toLowerCase()}`;

    await setDoc(productRef, {
      id: p.id,
      name: p.name,
      category: p.category,
      brand: p.brand || 'OGhaitong',
      price: Number(p.price),
      discount_price: p.compare_at_price ? Number(p.compare_at_price) : null,
      stock: Number(p.stock),
      rating: pAny.rating || 4.8,
      reviews_count: pAny.reviews_count || 12,
      description: p.description || '',
      specifications: formattedSpecs,
      features: pAny.features || 'Advanced ergonomic design',
      tags: formattedTags,
      image_url: p.image_url || '',
      created_at: p.created_at || new Date().toISOString(),
      updated_at: new Date().toISOString()
    }, { merge: true });
    console.log(`[Firebase Sync] Single product synced: ${p.name}`);
  } catch (error) {
    console.error('[Firebase Sync] Error syncing single product to Firestore:', error);
  }
}
