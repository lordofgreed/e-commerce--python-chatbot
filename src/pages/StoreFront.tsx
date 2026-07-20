import React, { useState, useMemo, useEffect, useRef } from 'react';
import { 
  Search, SlidersHorizontal, Plus, ArrowRight, Eye, Star, Clock, Truck, Battery, 
  Volume2, Music, Bluetooth, Headphones, ChevronLeft, ChevronRight, Sparkles, 
  Flame, ShoppingBag, ArrowUp, Send, CheckCircle, Smartphone, Laptop, Gamepad2, 
  Watch, Camera, Heart, HelpCircle, Gift, Users, RotateCcw, ShieldCheck, Mail,
  Mic, Radio, Monitor, MessageSquare, X
} from 'lucide-react';
import { Product, CartItem, Category, Brand, PromoBanner, Review } from '../types';
import { dbService } from '../services/db';
import { 
  mockAllProducts, flashSaleProducts, todaysDeals, popularBrands, 
  featuresList, customerReviews, categoryDataList 
} from '../data/mockStoreData';
import PremiumProductCard from '../components/PremiumProductCard';

interface StoreFrontProps {
  products: Product[];
  onAddToCart: (product: Product) => void;
  setCurrentView: (view: { page: string; productId?: string }) => void;
  cart: CartItem[];
}

export default function StoreFront({
  products,
  onAddToCart,
  setCurrentView,
  cart
}: StoreFrontProps) {
  const [search, setSearch] = useState('');
  const [selectedCategory, setSelectedCategory] = useState('All');
  const [sortBy, setSortBy] = useState('featured');
  const [heroHeadphonesSrc, setHeroHeadphonesSrc] = useState('/images/ChatGPT Image Jul 6, 2026, 01_16_41 AM.png');
  const [imageError, setImageError] = useState(false);

  // Database Driven States
  const [dbCategories, setDbCategories] = useState<Category[]>([]);
  const [dbBrands, setDbBrands] = useState<Brand[]>([]);
  const [dbBanners, setDbBanners] = useState<PromoBanner[]>([]);
  const [dbReviews, setDbReviews] = useState<Review[]>([]);
  const [dbSettings, setDbSettings] = useState<any>(null);
  const [flashSaleConfig, setFlashSaleConfig] = useState<any>(null);
  const [trendingProducts, setTrendingProducts] = useState<Product[]>([]);
  const [bestSellers, setBestSellers] = useState<Product[]>([]);
  const [newArrivals, setNewArrivals] = useState<Product[]>([]);
  const [recommendedProducts, setRecommendedProducts] = useState<Product[]>([]);
  const [recentlyViewedProducts, setRecentlyViewedProducts] = useState<Product[]>([]);

  // Hero Slider State
  const [currentHeroSlide, setCurrentHeroSlide] = useState(0);

  // Countdown timer state
  const [timeLeft, setTimeLeft] = useState({ hours: 4, minutes: 19, seconds: 48 });

  // Newsletter subscription
  const [newsletterEmail, setNewsletterEmail] = useState('');
  const [subscribed, setSubscribed] = useState(false);

  // Chatbot States
  const [isChatOpen, setIsChatOpen] = useState(false);
  const [chatInput, setChatInput] = useState('');
  const [chatMessages, setChatMessages] = useState([
    { role: 'bot', text: "Hello 👋\n\nI'm **Oghaitong**, your AI shopping assistant.\n\nHow can I help you today?" }
  ]);
  const [isBotTyping, setIsBotTyping] = useState(false);
  const [chatSessionState, setChatSessionState] = useState<any>({});
  const [quickReplies, setQuickReplies] = useState<string[]>([]);
  const [showWelcomeBubble, setShowWelcomeBubble] = useState(true);

  // Floating bubble auto-reappear delay when chat is closed
  useEffect(() => {
    let timer: NodeJS.Timeout;
    if (!isChatOpen) {
      // Reappear after 15 seconds of inactivity/closed status
      timer = setTimeout(() => {
        setShowWelcomeBubble(true);
      }, 15000);
    } else {
      setShowWelcomeBubble(false);
    }
    return () => clearTimeout(timer);
  }, [isChatOpen]);

  // Draggable Chat Position State
  const [chatPosition, setChatPosition] = useState<{ x: number; y: number } | null>(null);
  const [isDragging, setIsDragging] = useState(false);
  const dragStartPos = useRef({ x: 0, y: 0, width: 0, height: 0 });
  const chatWindowRef = useRef<HTMLDivElement>(null);

  const handleMouseDown = (e: React.MouseEvent<HTMLDivElement>) => {
    // Prevent dragging if user clicks a button (like close)
    if ((e.target as HTMLElement).closest('button')) return;
    if (!chatWindowRef.current) return;
    
    const rect = chatWindowRef.current.getBoundingClientRect();
    dragStartPos.current = {
      x: e.clientX - rect.left,
      y: e.clientY - rect.top,
      width: rect.width,
      height: rect.height
    };
    setIsDragging(true);
  };

  const handleTouchStart = (e: React.TouchEvent<HTMLDivElement>) => {
    if ((e.target as HTMLElement).closest('button')) return;
    if (!chatWindowRef.current) return;
    
    const touch = e.touches[0];
    const rect = chatWindowRef.current.getBoundingClientRect();
    dragStartPos.current = {
      x: touch.clientX - rect.left,
      y: touch.clientY - rect.top,
      width: rect.width,
      height: rect.height
    };
    setIsDragging(true);
  };

  useEffect(() => {
    if (!isDragging) return;

    const handleMouseMove = (e: MouseEvent) => {
      const newX = Math.max(0, Math.min(e.clientX - dragStartPos.current.x, window.innerWidth - dragStartPos.current.width));
      // Keep proper spacing from header / navigation (min Y of 80px)
      const newY = Math.max(80, Math.min(e.clientY - dragStartPos.current.y, window.innerHeight - dragStartPos.current.height - 12));
      setChatPosition({ x: newX, y: newY });
    };

    const handleTouchMove = (e: TouchEvent) => {
      const touch = e.touches[0];
      const newX = Math.max(0, Math.min(touch.clientX - dragStartPos.current.x, window.innerWidth - dragStartPos.current.width));
      const newY = Math.max(80, Math.min(touch.clientY - dragStartPos.current.y, window.innerHeight - dragStartPos.current.height - 12));
      setChatPosition({ x: newX, y: newY });
    };

    const handleMouseUp = () => setIsDragging(false);

    window.addEventListener('mousemove', handleMouseMove);
    window.addEventListener('mouseup', handleMouseUp);
    window.addEventListener('touchmove', handleTouchMove, { passive: true });
    window.addEventListener('touchend', handleMouseUp);

    return () => {
      window.removeEventListener('mousemove', handleMouseMove);
      window.removeEventListener('mouseup', handleMouseUp);
      window.removeEventListener('touchmove', handleTouchMove);
      window.removeEventListener('touchend', handleMouseUp);
    };
  }, [isDragging]);

  // Chat scroll bottom ref
  const chatBottomRef = useRef<HTMLDivElement>(null);

  useEffect(() => {
    if (isChatOpen && chatBottomRef.current) {
      setTimeout(() => {
        chatBottomRef.current?.scrollIntoView({ behavior: 'smooth' });
      }, 80);
    }
  }, [chatMessages, isBotTyping, isChatOpen]);

  // Carousel Refs
  const flashSaleRef = useRef<HTMLDivElement>(null);
  const trendingRef = useRef<HTMLDivElement>(null);
  const reviewsRef = useRef<HTMLDivElement>(null);
  const recentlyViewedRef = useRef<HTMLDivElement>(null);

  // Hero Slider Data Configuration
  const heroSlides = useMemo(() => [
    {
      id: 'audio-pro',
      badge: 'Pro Edition Drop',
      titleMain: 'Aura',
      titleHighlight: 'Unleashed.',
      desc: 'Elevate your setup with studio-grade clarity. Engineered for total immersion, crystal-clear comms, and a competitive edge.',
      category: 'Audio',
      priceLabel: '50% OFF',
      imageSrc: heroHeadphonesSrc,
      fallbackIcon: <Headphones className="w-24 h-24 text-white/50 mb-4" />,
      features: [
        { icon: <Volume2 className="w-4 h-4 text-violet-400" />, title: 'Active ANC', sub: 'Zero Distractions', color: 'bg-violet-500/20' },
        { icon: <Battery className="w-4 h-4 text-cyan-400" />, title: '40H Life', sub: 'Tournament Ready', color: 'bg-cyan-500/20' },
        { icon: <Bluetooth className="w-4 h-4 text-fuchsia-400" />, title: 'Zero Latency', sub: 'BT 5.4 Connect', color: 'bg-fuchsia-500/20' }
      ],
      gradientText: 'from-cyan-300 via-violet-300 to-fuchsia-300'
    },
    {
      id: 'mobile-esports',
      badge: 'Mobile Pro Gear',
      titleMain: 'Dominate',
      titleHighlight: 'The Arena.',
      desc: 'Tournament-grade mobile accessories. Ultra-responsive triggers and advanced thermal cooling for extended competitive scrims.',
      category: 'Gaming',
      priceLabel: 'NEW DROP',
      imageSrc: 'https://images.unsplash.com/photo-1612287230202-1ff1d85d1bdf?w=500&auto=format&fit=crop&q=80',
      fallbackIcon: <Smartphone className="w-24 h-24 text-white/50 mb-4" />,
      features: [
        { icon: <Gamepad2 className="w-4 h-4 text-emerald-400" />, title: '1ms Input', sub: 'Hyper-Fast', color: 'bg-emerald-500/20' },
        { icon: <Flame className="w-4 h-4 text-orange-400" />, title: 'Cryo-Cool', sub: 'Active Thermal', color: 'bg-orange-500/20' },
        { icon: <Battery className="w-4 h-4 text-blue-400" />, title: 'Pass-Through', sub: 'Charge & Play', color: 'bg-blue-500/20' }
      ],
      gradientText: 'from-emerald-300 via-blue-300 to-teal-300'
    },
    {
      id: 'stream-broadcast',
      badge: 'Studio Setup',
      titleMain: 'Broadcast',
      titleHighlight: 'Perfection.',
      desc: 'Professional capture cards, dynamic mics, and stream controllers for seamless live broadcast integration and audience engagement.',
      category: 'Electronics',
      priceLabel: 'SAVE 20%',
      imageSrc: 'https://images.unsplash.com/photo-1598550476439-6847785fcea6?w=500&auto=format&fit=crop&q=80',
      fallbackIcon: <Mic className="w-24 h-24 text-white/50 mb-4" />,
      features: [
        { icon: <Monitor className="w-4 h-4 text-rose-400" />, title: '4K Capture', sub: '60FPS Passthrough', color: 'bg-rose-500/20' },
        { icon: <Radio className="w-4 h-4 text-pink-400" />, title: 'Cardioid', sub: 'Studio Voice', color: 'bg-pink-500/20' },
        { icon: <SlidersHorizontal className="w-4 h-4 text-amber-400" />, title: 'Live Mix', sub: 'Quick Controls', color: 'bg-amber-500/20' }
      ],
      gradientText: 'from-rose-300 via-pink-300 to-amber-300'
    }
  ], [heroHeadphonesSrc]);

  // Fetch dynamic database configurations
  useEffect(() => {
    async function fetchStoreConfig() {
      try {
        const [cats, brands, banners, reviews, settings, fsConfig, trending, best, news, recs] = await Promise.all([
          dbService.getCategories(),
          dbService.getBrands(),
          dbService.getBanners(),
          dbService.getReviews(),
          dbService.getWebsiteSettings(),
          dbService.getFlashSaleConfig(),
          dbService.getTrendingProducts(),
          dbService.getBestSellers(),
          dbService.getNewArrivals(8),
          dbService.getRecommendedProducts()
        ]);

        setDbCategories(cats.filter(c => c.enabled));
        setDbBrands(brands.filter(b => b.enabled).sort((a, b) => a.display_order - b.display_order));
        setDbBanners(banners.filter(b => b.enabled));
        setDbReviews(reviews.filter(r => r.status === 'approved'));
        setDbSettings(settings);
        setFlashSaleConfig(fsConfig);
        setTrendingProducts(trending);
        setBestSellers(best);
        setNewArrivals(news);
        setRecommendedProducts(recs);

        const recStored = localStorage.getItem('ec_recently_viewed');
        if (recStored) {
          const ids: string[] = JSON.parse(recStored);
          const matched = ids.map(id => products.find(p => p.id === id)).filter(Boolean) as Product[];
          setRecentlyViewedProducts(matched.filter(p => p.product_status !== 'draft'));
        } else {
          setRecentlyViewedProducts(products.filter(p => p.product_status !== 'draft').slice(1, 6));
        }
      } catch (err) {
        console.error('Error fetching storefront database configurations:', err);
      }
    }
    fetchStoreConfig();
  }, [products]);

  // Auto-advance Hero Slider
  useEffect(() => {
    const slideTimer = setInterval(() => {
      setCurrentHeroSlide((prev) => (prev + 1) % heroSlides.length);
    }, 6000); 
    return () => clearInterval(slideTimer);
  }, [heroSlides.length]);

  // Live countdown effect based on Database date
  useEffect(() => {
    if (!flashSaleConfig || !flashSaleConfig.end_date) {
      const timer = setInterval(() => {
        setTimeLeft(prev => {
          if (prev.seconds > 0) return { ...prev, seconds: prev.seconds - 1 };
          if (prev.minutes > 0) return { ...prev, minutes: prev.minutes - 1, seconds: 59 };
          if (prev.hours > 0) return { hours: prev.hours - 1, minutes: 59, seconds: 59 };
          return { hours: 23, minutes: 59, seconds: 59 };
        });
      }, 1000);
      return () => clearInterval(timer);
    }

    const calculateTime = () => {
      const now = Date.now();
      const end = new Date(flashSaleConfig.end_date).getTime();
      const diff = end - now;
      if (diff <= 0) return { hours: 0, minutes: 0, seconds: 0, expired: true };
      const hours = Math.floor(diff / (1000 * 60 * 60));
      const minutes = Math.floor((diff % (1000 * 60 * 60)) / (1000 * 60));
      const seconds = Math.floor((diff % (1000 * 60)) / 1000);
      return { hours, minutes, seconds, expired: false };
    };

    setTimeLeft(calculateTime());

    const timer = setInterval(() => {
      const time = calculateTime();
      setTimeLeft({ hours: time.hours, minutes: time.minutes, seconds: time.seconds });
      if (time.expired) {
        clearInterval(timer);
        setFlashSaleConfig((prev: any) => prev ? { ...prev, enabled: false } : null);
      }
    }, 1000);

    return () => clearInterval(timer);
  }, [flashSaleConfig?.end_date]);


  // =======================================================================
  // ONLINE PYTHON-BACKED CUSTOMER SUPPORT CHATBOT LOGIC
  // =======================================================================
  const sendChatToBackend = async (userMsg: string, currentHistory: any[]) => {
    try {
      // Reconstruct logged in customer profile from local storage
      const storedUser = localStorage.getItem('ec_current_user');
      const currentUserProfile = storedUser ? JSON.parse(storedUser) : null;

      // Reconstruct customer orders history from local storage
      const storedOrders = localStorage.getItem('ec_orders');
      const ordersList = storedOrders ? JSON.parse(storedOrders) : [];

      const response = await fetch('/api/chat', {
        method: 'POST',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify({
          message: userMsg,
          history: currentHistory.slice(-10).map(m => ({ role: m.role, text: m.text })),
          sessionContext: {
            session_state: chatSessionState,
            currentUser: currentUserProfile,
            orders: ordersList,
            products: products,
          }
        })
      });
      
      if (!response.ok) {
        throw new Error('Network response was not ok');
      }
      
      const data = await response.json();
      setChatMessages(prev => [...prev, { role: 'bot', text: data.reply }]);
      if (data.session_state) {
        setChatSessionState(data.session_state);
      }
      if (data.quick_replies) {
        setQuickReplies(data.quick_replies);
      }
    } catch (error) {
      console.warn('Chatbot server endpoint unavailable, utilizing smart client-side assistant fallback:', error);
      
      // Smart Client-Side Fallback System (Ensures 100% chatbot uptime on static / serverless deployments)
      const storedUser = localStorage.getItem('ec_current_user');
      const currentUserProfile = storedUser ? JSON.parse(storedUser) : null;
      const storedOrders = localStorage.getItem('ec_orders');
      const ordersList = storedOrders ? JSON.parse(storedOrders) : [];

      const lowerMsg = userMsg.toLowerCase();
      let reply = "";

      if (lowerMsg.includes("track") || lowerMsg.includes("status") || lowerMsg.includes("order status") || lowerMsg.includes("where is my")) {
        if (ordersList && ordersList.length > 0) {
          const latest = ordersList[0];
          reply = `Here is your latest order status:\n\n` +
                  `📦 **Order ID:** #${latest.id || latest.order_id || 'OH-98241'}\n` +
                  `📅 **Date:** ${new Date(latest.created_at || latest.date || Date.now()).toLocaleDateString()}\n` +
                  `💰 **Total:** ₹${latest.total_price || latest.total || '0'}\n` +
                  `🟡 **Status:** ${latest.status || 'Processing'}\n\n` +
                  `Standard shipping takes **3-5 business days** depending on your region. Once your package is shipped, a tracking link will be sent to your email! 🚚`;
        } else {
          reply = `I couldn't find any recent orders associated with your profile. Please make sure you are logged in, or check your order history in your **User Dashboard**! 🔍`;
        }
      } else if (lowerMsg.includes("cancel") || lowerMsg.includes("cancellation")) {
        if (ordersList && ordersList.length > 0) {
          const latest = ordersList[0];
          const canCancel = latest.status === 'Pending' || latest.status === 'Processing';
          if (canCancel) {
            reply = `Your latest order **#${latest.id || latest.order_id}** is eligible for cancellation (within 2 hours of placement).\n\n` +
                    `To cancel this order, please visit your **User Dashboard** or contact our support team at support@oghaitong.com with your Order ID! 🛑`;
          } else {
            reply = `Your latest order **#${latest.id || latest.order_id}** has already been processed or shipped, so it cannot be cancelled automatically. You can initiate a hassle-free return once it arrives! 📦`;
          }
        } else {
          reply = `You don't have any recent orders to cancel. If you recently placed an order as a guest, please email support@oghaitong.com! ✉️`;
        }
      } else if (lowerMsg.includes("refund")) {
        reply = `Refunds are processed within **2-3 business days** after we receive and inspect your returned gear. The funds will be credited back to your original payment method. 💳`;
      } else if (lowerMsg.includes("shipping") || lowerMsg.includes("delivery") || lowerMsg.includes("speed")) {
        reply = `We offer **Free Standard Global Shipping** on all premium OGhaitong gear! Delivery usually takes **3-5 business days** depending on your location. Once your order ships, tracking details will be emailed to you instantly. 🚚`;
      } else if (lowerMsg.includes("return") || lowerMsg.includes("replace") || lowerMsg.includes("exchange")) {
        reply = `We support a **30-day hassle-free return window** for all unused products in their original packaging. To initiate a return or replacement, please email us at support@oghaitong.com with your order number! 🔄`;
      } else if (lowerMsg.includes("warranty") || lowerMsg.includes("guarantee")) {
        reply = `All premium OGhaitong tactical gear is backed by our **1-Year Limited Hardware Warranty** covering any manufacturing or performance defects. 🛡️`;
      } else if (lowerMsg.includes("offer") || lowerMsg.includes("coupon") || lowerMsg.includes("promo") || lowerMsg.includes("discount")) {
        reply = `Here are the active promo codes for you today:\n\n1. **WELCOME10** - 10% off on your first purchase!\n2. **OGGAMER10** - 10% off for purchases over ₹1,000.\n\nApply these codes at checkout to unlock your exclusive premium discounts! 🎁`;
      } else if (lowerMsg.includes("contact") || lowerMsg.includes("support") || lowerMsg.includes("help") || lowerMsg.includes("email") || lowerMsg.includes("phone") || lowerMsg.includes("human")) {
        reply = `Our human customer support squads are standing by! You can reach us at:\n\n📧 **Email:** support@oghaitong.com\n📞 **Phone:** +91 98765 43210\n\nWe respond to all inquiries within 12-24 hours. 📞`;
      } else if (lowerMsg.includes("address") || lowerMsg.includes("location")) {
        reply = `You can update your delivery address within **2 hours** of placing your order. Please email support@oghaitong.com with your order number and the new address as soon as possible so our dispatch team can intercept it! 📍`;
      } else if (lowerMsg.includes("esports") || lowerMsg.includes("gaming") || lowerMsg.includes("mobile legends")) {
        reply = `Looking to gear up for the FAI8 Pro League or AuraHILLS community scrims? Check out our Gaming section for tournament-grade tactical mobile triggers and active cryo-cooling accessories perfect for Mobile Legends: Bang Bang! 🎮`;
      } else if (lowerMsg.includes("audio") || lowerMsg.includes("headphone") || lowerMsg.includes("latency") || lowerMsg.includes("anc")) {
        reply = `Our Aura Unleashed Pro series headphones feature dynamic hybrid ANC, 40-hour battery life, and Bluetooth 5.4 zero-latency connection. 🎧`;
      } else if (lowerMsg.includes("hello") || lowerMsg.includes("hi") || lowerMsg.includes("hey") || lowerMsg.includes("greetings")) {
        reply = `Hello 👋\n\nI'm **Oghaitong**, your AI shopping assistant. How can I help you today? ⚡`;
      } else if (lowerMsg.includes("product") || lowerMsg.includes("recommend") || lowerMsg.includes("keyboard") || lowerMsg.includes("mouse") || lowerMsg.includes("triggers") || lowerMsg.includes("cooler") || lowerMsg.includes("accessories")) {
        const keyword = lowerMsg.includes("keyboard") ? "keyboard" :
                        lowerMsg.includes("mouse") ? "mouse" :
                        lowerMsg.includes("triggers") ? "trigger" :
                        lowerMsg.includes("cooler") ? "cool" : "premium";
        const matches = products.filter(p => 
          p.name.toLowerCase().includes(keyword) || 
          p.category.toLowerCase().includes(keyword) || 
          p.description.toLowerCase().includes(keyword)
        ).slice(0, 3);

        if (matches.length > 0) {
          reply = `Here are some highly recommended products based on your interest in **${keyword}**:\n\n` +
                  matches.map(p => `🛍 **${p.name}**\n💰 Price: ₹${p.price}\n⭐ Rating: ${(p as any).rating || 4.8}/5\n📝 ${p.description}`).join('\n\n');
        } else {
          reply = `I would love to recommend some products! Check out our top-sellers:\n\n` +
                  products.slice(0, 3).map(p => `🛍 **${p.name}** - ₹${p.price}`).join('\n');
        }
      } else {
        reply = `I am currently running in offline support mode, but I can help you with many things! Please try asking about:\n\n` +
                `• **Shipping Speed** & Delivery times\n` +
                `• **Returns** or Refund policy\n` +
                `• **Tracking** your latest order\n` +
                `• **Active Promo Codes** or Coupons\n` +
                `• **Warranty Information**\n` +
                `• Or type **Contact Support** to reach a human helper! ✉️`;
      }

      setChatMessages(prev => [...prev, { role: 'bot', text: reply }]);
      setQuickReplies([
        "📦 Track My Order",
        "❌ Cancel My Order",
        "↩ Return / Replace Item",
        "💰 Refund Status",
        "🚚 Shipping Information",
        "💳 Payment Issues",
        "📍 Update Delivery Address",
        "🛍 Product Information",
        "🎁 Offers & Coupons",
        "📞 Contact Support",
        "❓ FAQ"
      ]);
    } finally {
      setIsBotTyping(false);
    }
  };

  const handleSendMessage = async (e: React.FormEvent) => {
    e.preventDefault();
    if (!chatInput.trim()) return;

    const userMsg = chatInput.trim();
    
    // 1. Add user message to UI immediately
    const updatedMessages = [...chatMessages, { role: 'user', text: userMsg }];
    setChatMessages(updatedMessages);
    setChatInput('');
    setIsBotTyping(true); // Show typing indicator

    await sendChatToBackend(userMsg, updatedMessages);
  };

  const handleQuickReplyClick = async (replyText: string) => {
    if (isBotTyping) return;

    // 1. Add quick reply option as user message to UI immediately
    const updatedMessages = [...chatMessages, { role: 'user', text: replyText }];
    setChatMessages(updatedMessages);
    setIsBotTyping(true); // Show typing indicator

    await sendChatToBackend(replyText, updatedMessages);
  };


  const scrollContainer = (ref: React.RefObject<HTMLDivElement>, direction: 'left' | 'right') => {
    if (ref.current) {
      const scrollAmount = ref.current.clientWidth * 0.8;
      ref.current.scrollBy({
        left: direction === 'left' ? -scrollAmount : scrollAmount,
        behavior: 'smooth'
      });
    }
  };

  const handleCategorySelect = (catName: string) => {
    setSelectedCategory(catName);
    const catalogSection = document.getElementById('catalog-section');
    if (catalogSection) catalogSection.scrollIntoView({ behavior: 'smooth', block: 'start' });
  };

  const categories = useMemo(() => {
    const list = new Set(products.map(p => p.category));
    return ['All', ...Array.from(list)];
  }, [products]);

  const filteredProducts = useMemo(() => {
    let result = [...products];
    if (search.trim()) {
      const term = search.toLowerCase();
      result = result.filter(
        p => p.name.toLowerCase().includes(term) || p.description.toLowerCase().includes(term)
      );
    }
    if (selectedCategory !== 'All') {
      result = result.filter(p => p.category === selectedCategory);
    }
    if (sortBy === 'price-low') result.sort((a, b) => a.price - b.price);
    else if (sortBy === 'price-high') result.sort((a, b) => b.price - a.price);
    else if (sortBy === 'newest') result.sort((a, b) => new Date(b.created_at || '').getTime() - new Date(a.created_at || '').getTime());
    return result;
  }, [products, search, selectedCategory, sortBy]);

  const getCartQuantity = (productId: string) => {
    const item = cart.find(c => c.product.id === productId);
    return item ? item.quantity : 0;
  };

  // --- DYNAMIC DATA COMPUTATIONS ---
  const categoriesToUse = useMemo(() => {
    if (dbCategories.length > 0) {
      return dbCategories.map(cat => {
        const count = products.filter(p => p.category === cat.name && p.product_status !== 'draft').length;
        const icon = cat.icon || '📦';
        return { id: cat.id, name: cat.name, icon, count };
      });
    }
    return categoryDataList;
  }, [dbCategories, products]);

  const dealsToUse = useMemo(() => {
    const discounted = products.filter(p => p.compare_at_price && p.compare_at_price > p.price && p.product_status !== 'draft');
    if (discounted.length > 0) {
      return discounted.slice(0, 4).map((p) => ({
        id: p.id,
        title: p.name,
        badge: 'SAVE ' + Math.round(((p.compare_at_price! - p.price) / p.compare_at_price!) * 100) + '%',
        image: p.image_url,
        price: '₹' + p.price.toLocaleString(),
        category: p.category
      }));
    }
    return todaysDeals;
  }, [products]);

  const flashSaleProductsToUse = useMemo(() => {
    const list = products.filter(p => p.flash_sale && p.product_status !== 'draft');
    if (list.length > 0) return list;
    return products.filter(p => p.product_status !== 'draft').slice(0, 5);
  }, [products]);

  const newArrivalsToUse = useMemo(() => {
    return newArrivals.length > 0 ? newArrivals : products.filter(p => p.product_status !== 'draft').slice(0, 8);
  }, [newArrivals, products]);

  const bestSellersToUse = useMemo(() => {
    return bestSellers.length > 0 ? bestSellers : products.filter(p => p.product_status !== 'draft').slice(2, 6);
  }, [bestSellers, products]);

  const trendingToUse = useMemo(() => {
    return trendingProducts.length > 0 ? trendingProducts : products.filter(p => p.product_status !== 'draft').slice(3, 8);
  }, [trendingProducts, products]);

  const recommendedToUse = useMemo(() => {
    return recommendedProducts.length > 0 ? recommendedProducts : products.filter(p => p.product_status !== 'draft').slice(4, 8);
  }, [recommendedProducts, products]);

  const recentlyViewedToUse = useMemo(() => {
    return recentlyViewedProducts.length > 0 ? recentlyViewedProducts : products.filter(p => p.product_status !== 'draft').slice(1, 5);
  }, [recentlyViewedProducts, products]);

  const brandsToUse = useMemo(() => {
    return dbBrands.length > 0 ? dbBrands : popularBrands;
  }, [dbBrands]);

  const reviewsToUse = useMemo(() => {
    return dbReviews.length > 0 ? dbReviews : customerReviews;
  }, [dbReviews]);

  const activeBanner = useMemo(() => dbBanners.find(b => b.enabled), [dbBanners]);
  const activeHero = heroSlides[currentHeroSlide];

  const renderFlashSale = () => {
    const isFsEnabled = flashSaleConfig?.enabled ?? true;
    if (!isFsEnabled) return null;

    const title = flashSaleConfig?.title || "Flash Sale";
    const subtitle = flashSaleConfig?.subtitle || "Incredible limited-quantity prices expiring shortly.";
    const offerBadge = flashSaleConfig?.offer_badge || "Ends Today";

    return (
      <section className="mt-32 animate-slide-up" style={{ animationDelay: '0.1s' }} id="section-flash-sale">
        <div className="flex flex-col sm:flex-row sm:items-end sm:justify-between gap-6 mb-10">
          <div className="space-y-3">
            <span className="px-3 py-1 bg-gradient-to-r from-rose-500 to-pink-600 text-[10px] font-extrabold text-white rounded-full tracking-widest uppercase shadow-[0_4px_10px_rgba(225,29,72,0.3)] animate-pulse inline-flex items-center space-x-1.5">
              <Clock className="w-3 h-3" />
              <span>{offerBadge}</span>
            </span>
            <h2 className="font-display text-4xl sm:text-5xl font-black text-slate-900 tracking-tight">
              {title}
            </h2>
          </div>

          <div className="flex items-center gap-4">
            <div className="flex items-center space-x-1.5 bg-slate-900 px-4 py-2.5 rounded-full text-white shadow-xl">
              <span className="text-[10px] uppercase font-bold tracking-widest text-slate-400 mr-2">Ends In</span>
              <span className="w-7 text-center font-mono font-bold text-base">{timeLeft.hours.toString().padStart(2, '0')}</span>
              <span className="text-rose-500 animate-pulse">:</span>
              <span className="w-7 text-center font-mono font-bold text-base">{timeLeft.minutes.toString().padStart(2, '0')}</span>
              <span className="text-rose-500 animate-pulse">:</span>
              <span className="w-7 text-center font-mono font-bold text-base text-rose-400">{timeLeft.seconds.toString().padStart(2, '0')}</span>
            </div>

            <div className="flex space-x-2 hidden sm:flex">
              <button
                onClick={() => scrollContainer(flashSaleRef, 'left')}
                className="w-12 h-12 rounded-full border border-slate-200 flex items-center justify-center hover:bg-slate-900 hover:text-white hover:border-slate-900 transition-all duration-300 active:scale-95"
              >
                <ChevronLeft className="w-5 h-5" />
              </button>
              <button
                onClick={() => scrollContainer(flashSaleRef, 'right')}
                className="w-12 h-12 rounded-full border border-slate-200 flex items-center justify-center hover:bg-slate-900 hover:text-white hover:border-slate-900 transition-all duration-300 active:scale-95"
              >
                <ChevronRight className="w-5 h-5" />
              </button>
            </div>
          </div>
        </div>

        <div 
          ref={flashSaleRef}
          className="flex overflow-x-auto gap-6 pb-8 scrollbar-none snap-x snap-mandatory px-2"
        >
          {flashSaleProductsToUse.map((prod) => (
            <div key={prod.id} className="min-w-[300px] sm:min-w-[340px] max-w-[340px] snap-start shrink-0 transform transition-all duration-300">
              <PremiumProductCard
                product={prod}
                onAddToCart={onAddToCart}
                onQuickView={(id) => setCurrentView({ page: 'detail', productId: id })}
                inCartQty={getCartQuantity(prod.id)}
              />
            </div>
          ))}
        </div>
      </section>
    );
  };

  const renderCategories = () => {
    return (
      <section className="mt-32 animate-slide-up" style={{ animationDelay: '0.2s' }} id="section-categories">
        <div className="flex items-end justify-between mb-10">
          <div>
            <h2 className="font-display text-4xl sm:text-5xl font-black text-slate-900 tracking-tight">Explore Categories</h2>
            <p className="text-sm text-slate-500 font-medium mt-3">Curated tech architectures tailored for specific use cases.</p>
          </div>
        </div>

        <div className="grid grid-cols-2 md:grid-cols-4 gap-4 sm:gap-6 auto-rows-[180px]">
          {categoriesToUse.slice(0, 5).map((cat, idx) => {
            const isHero = idx === 0;
            const isWide = idx === 1;

            return (
              <div
                key={cat.id}
                onClick={() => handleCategorySelect(cat.name)}
                className={`group relative overflow-hidden rounded-[2rem] flex flex-col justify-between p-6 sm:p-8 cursor-pointer active:scale-[0.98] transition-all duration-500 ${
                  isHero 
                    ? 'col-span-2 row-span-2 bg-gradient-to-br from-violet-600 to-cyan-500 text-white' 
                    : isWide
                      ? 'col-span-2 row-span-1 bg-slate-900 text-white'
                      : 'col-span-1 row-span-1 bg-slate-100/50 hover:bg-slate-100 text-slate-900'
                }`}
              >
                {isHero && (
                  <>
                    <div className="absolute top-0 right-0 w-64 h-64 bg-white/10 rounded-full blur-[60px] pointer-events-none transform translate-x-1/2 -translate-y-1/2" />
                    <div className="absolute bottom-0 left-0 w-64 h-64 bg-cyan-400/20 rounded-full blur-[60px] pointer-events-none transform -translate-x-1/2 translate-y-1/2" />
                  </>
                )}

                <div className="flex items-start justify-between relative z-10">
                  <div className={`w-14 h-14 rounded-2xl flex items-center justify-center text-3xl transform group-hover:scale-110 group-hover:rotate-3 transition-transform duration-500 ${isHero || isWide ? 'bg-white/20 backdrop-blur-md' : 'bg-white shadow-sm'}`}>
                    {cat.icon}
                  </div>
                  <span className={`text-[10px] font-mono font-bold px-3 py-1 rounded-full border ${
                    isHero || isWide ? 'bg-white/10 border-white/20 text-white' : 'bg-white border-slate-200 text-slate-500'
                  }`}>
                    {cat.count} Items
                  </span>
                </div>

                <div className="relative z-10">
                  <h4 className={`font-display font-black tracking-tight ${isHero ? 'text-3xl' : 'text-xl'}`}>
                    {cat.name}
                  </h4>
                  <div className="flex items-center space-x-2 mt-2 opacity-80 group-hover:opacity-100 transition-opacity">
                    <span className="text-xs font-bold uppercase tracking-widest">Browse Vault</span>
                    <ArrowRight className="w-3.5 h-3.5 transform group-hover:translate-x-1.5 transition-transform" />
                  </div>
                </div>
              </div>
            );
          })}
        </div>
      </section>
    );
  };

  const renderTodaysDeals = () => {
    return (
      <section className="mt-32 animate-slide-up" style={{ animationDelay: '0.1s' }} id="section-todays-deals">
        <div className="flex items-end justify-between mb-10">
          <div>
            <h2 className="font-display text-4xl sm:text-5xl font-black text-slate-900 tracking-tight">Today's Deals</h2>
          </div>
          <button
            onClick={() => handleCategorySelect('All')}
            className="hidden sm:flex items-center space-x-2 px-6 py-3 rounded-full border border-slate-200 text-sm font-bold text-slate-700 hover:bg-slate-900 hover:text-white transition-all active:scale-95"
          >
            <span>View All Deals</span>
            <ArrowRight className="w-4 h-4" />
          </button>
        </div>

        <div className="grid grid-cols-1 lg:grid-cols-12 gap-6">
          <div className="relative rounded-[2.5rem] overflow-hidden bg-slate-100 p-8 sm:p-12 lg:col-span-5 min-h-[460px] group cursor-pointer flex flex-col">
            <div className="absolute top-0 right-0 p-8 w-full flex justify-end z-10">
              <span className="px-4 py-2 bg-rose-500 text-[10px] font-black text-white tracking-widest rounded-full uppercase shadow-[0_4px_15px_rgba(225,29,72,0.3)]">
                Feature Deal
              </span>
            </div>
            
            <div className="flex-1 flex items-center justify-center relative z-0 mt-8 mb-4">
              <img 
                src="https://images.unsplash.com/photo-1546435770-a3e426bf472b?w=500&auto=format&fit=crop&q=80" 
                alt="Headphones" 
                className="w-full max-h-64 object-contain mix-blend-multiply drop-shadow-2xl group-hover:scale-105 transition-transform duration-700" 
              />
            </div>

            <div className="relative z-10 bg-white/80 backdrop-blur-xl p-6 rounded-3xl border border-white shadow-[0_10px_30px_rgba(0,0,0,0.05)]">
              <h3 className="font-display text-2xl font-black text-slate-900 leading-tight">Pro Studio Wireless ANC</h3>
              <div className="flex items-center gap-3 mt-3">
                <span className="text-xl font-mono font-black text-violet-600">₹8,999</span>
                <span className="text-sm text-slate-400 line-through">₹14,999</span>
              </div>
            </div>
          </div>

          <div className="lg:col-span-7 grid grid-cols-2 gap-4 sm:gap-6">
            {dealsToUse.map((deal) => (
              <div
                key={deal.id}
                onClick={() => handleCategorySelect(deal.category)}
                className="group relative bg-white border border-slate-100 rounded-[2rem] p-5 flex flex-col justify-between hover:shadow-[0_20px_40px_rgba(0,0,0,0.06)] hover:-translate-y-1 transition-all duration-300 cursor-pointer overflow-hidden active:scale-[0.98]"
              >
                <div className="absolute top-4 left-4 z-10">
                  <span className="px-3 py-1 bg-slate-900 text-[9px] font-black text-white rounded-full tracking-widest shadow-sm uppercase">
                    {deal.badge}
                  </span>
                </div>

                <div className="aspect-square w-full rounded-2xl bg-slate-50 flex items-center justify-center p-6 mb-4 overflow-hidden relative transition-colors">
                  <img
                    src={deal.image}
                    alt={deal.title}
                    loading="lazy"
                    referrerPolicy="no-referrer"
                    className="max-h-full max-w-full object-contain mix-blend-multiply transition-transform duration-700 group-hover:scale-110"
                  />
                </div>

                <div className="flex items-end justify-between gap-2 mt-auto">
                  <div>
                    <h4 className="font-display font-bold text-sm text-slate-900 truncate group-hover:text-violet-600 transition-colors">
                      {deal.title}
                    </h4>
                    <p className="text-[11px] text-slate-500 font-medium mt-1">
                      <span className="font-mono font-bold text-slate-800">{deal.price}</span>
                    </p>
                  </div>
                  <div className="w-10 h-10 rounded-full bg-slate-50 flex items-center justify-center group-hover:bg-slate-900 group-hover:text-white transition-colors">
                    <ArrowRight className="w-4 h-4" />
                  </div>
                </div>
              </div>
            ))}
          </div>
        </div>
      </section>
    );
  };

  const renderNewArrivals = () => {
    return (
      <section className="mt-32 animate-slide-up" style={{ animationDelay: '0.1s' }} id="section-new-arrivals">
        <div className="flex items-end justify-between mb-10">
          <div>
            <h2 className="font-display text-4xl sm:text-5xl font-black text-slate-900 tracking-tight">New Arrivals</h2>
            <p className="text-sm text-slate-500 font-medium mt-3">The latest drops in premium technology.</p>
          </div>
        </div>

        <div className="grid grid-cols-2 md:grid-cols-4 gap-4 sm:gap-6">
          {newArrivalsToUse.map((prod) => (
            <div key={prod.id} className="h-full">
              <PremiumProductCard
                product={prod}
                onAddToCart={onAddToCart}
                onQuickView={(id) => setCurrentView({ page: 'detail', productId: id })}
                inCartQty={getCartQuantity(prod.id)}
              />
            </div>
          ))}
        </div>
      </section>
    );
  };

  const renderBestSellers = () => {
    return (
      <section className="mt-32 animate-slide-up" id="section-best-sellers">
        <div className="flex items-end justify-between mb-10">
          <div>
            <h2 className="font-display text-4xl sm:text-5xl font-black text-slate-900 tracking-tight">Best Sellers</h2>
          </div>
        </div>

        <div className="grid grid-cols-2 md:grid-cols-4 gap-4 sm:gap-6">
          {bestSellersToUse.map((prod) => (
            <div key={prod.id} className="h-full">
              <PremiumProductCard
                product={prod}
                onAddToCart={onAddToCart}
                onQuickView={(id) => setCurrentView({ page: 'detail', productId: id })}
                inCartQty={getCartQuantity(prod.id)}
              />
            </div>
          ))}
        </div>
      </section>
    );
  };

  const renderTrendingNow = () => {
    return (
      <section className="mt-32 bg-slate-950 rounded-[3rem] p-8 sm:p-12 lg:p-16 animate-slide-up text-white" id="section-trending">
        <div className="flex flex-col sm:flex-row sm:items-end sm:justify-between gap-6 mb-12">
          <div className="space-y-3">
            <span className="px-3 py-1 bg-amber-500/20 text-[10px] font-bold text-amber-400 border border-amber-500/30 rounded-full tracking-widest uppercase">
              🔥 Trending
            </span>
            <h2 className="font-display text-4xl sm:text-5xl font-black tracking-tight">Trending Now</h2>
          </div>

          <div className="flex space-x-3">
            <button
              onClick={() => scrollContainer(trendingRef, 'left')}
              className="w-12 h-12 rounded-full border border-slate-800 bg-slate-900 flex items-center justify-center hover:bg-white hover:text-slate-900 hover:border-white transition-all duration-300 active:scale-95"
            >
              <ChevronLeft className="w-5 h-5" />
            </button>
            <button
              onClick={() => scrollContainer(trendingRef, 'right')}
              className="w-12 h-12 rounded-full border border-slate-800 bg-slate-900 flex items-center justify-center hover:bg-white hover:text-slate-900 hover:border-white transition-all duration-300 active:scale-95"
            >
              <ChevronRight className="w-5 h-5" />
            </button>
          </div>
        </div>

        <div 
          ref={trendingRef}
          className="flex overflow-x-auto gap-6 pb-6 scrollbar-none snap-x snap-mandatory"
        >
          {trendingToUse.map((prod) => {
            const weeklySales = (prod.name.length * 11) % 40 + 65;
            return (
              <div key={prod.id} className="min-w-[300px] sm:min-w-[340px] max-w-[340px] snap-start shrink-0 relative">
                <div className="absolute top-4 left-4 z-20 flex items-center space-x-1.5 bg-slate-900/80 backdrop-blur-md border border-slate-700/50 text-[9px] text-white font-bold px-3 py-1.5 rounded-full shadow-lg pointer-events-none uppercase tracking-wider">
                  <Flame className="w-3 h-3 text-amber-400" />
                  <span>{weeklySales} Bought This Week</span>
                </div>
                <div className="h-full rounded-[2rem] bg-slate-900 p-2 border border-slate-800">
                  <PremiumProductCard
                    product={prod}
                    onAddToCart={onAddToCart}
                    onQuickView={(id) => setCurrentView({ page: 'detail', productId: id })}
                    inCartQty={getCartQuantity(prod.id)}
                  />
                </div>
              </div>
            );
          })}
        </div>
      </section>
    );
  };

  const renderPromoBanner = () => {
    const bannerTitle = activeBanner?.title || "Summer Mega Sale";
    const bannerSubtitle = activeBanner?.subtitle || "Up to 60% OFF on Premium Electronics";
    const bannerDesc = activeBanner?.description || "Acquire next-level tech, premium noise-cancelling headgear, smart wearables, and professional camera gear. Free global dispatch applied automatically.";
    const bannerButtonText = activeBanner?.button_text || "Shop Now";
    const bannerImgSrc = activeBanner?.image_url || "https://images.unsplash.com/photo-1505740420928-5e560c06d30e?w=150&auto=format&fit=crop&q=80";

    return (
      <section className="mt-32 relative rounded-[3rem] overflow-hidden animate-slide-up bg-gradient-to-br from-violet-600 to-cyan-500" id="section-promo-banner">
        <div className="absolute inset-0 opacity-20">
          <svg className="w-full h-full" viewBox="0 0 100 100" preserveAspectRatio="none">
            <path fill="white" d="M0,100 C30,70 70,30 100,0 L100,100 Z" />
          </svg>
        </div>

        <div className="relative p-12 sm:p-20 text-white flex flex-col md:flex-row items-center justify-between gap-12 z-10">
          
          <div className="flex-1 max-w-xl space-y-6">
            <span className="px-4 py-1.5 bg-white/20 backdrop-blur-md text-xs font-bold text-white tracking-widest rounded-full uppercase border border-white/30 inline-block shadow-lg">
              Limited Time Offer
            </span>
            
            <div className="space-y-2">
              <h2 className="font-display text-5xl sm:text-7xl font-black tracking-tight leading-[0.95]">
                {bannerTitle}
              </h2>
              <p className="font-display text-xl sm:text-2xl font-bold text-cyan-100">
                {bannerSubtitle}
              </p>
            </div>

            <p className="text-sm text-white/80 font-medium leading-relaxed max-w-md">
              {bannerDesc}
            </p>

            <div className="pt-4">
              <button
                onClick={() => handleCategorySelect('All')}
                className="bg-white text-violet-900 active:scale-95 transition-all duration-300 font-black text-sm py-4 px-10 rounded-full flex items-center space-x-3 shadow-xl hover:shadow-2xl cursor-pointer"
              >
                <span>{bannerButtonText}</span>
                <ArrowRight className="w-4 h-4" />
              </button>
            </div>
          </div>

          <div className="flex-1 flex justify-center lg:justify-end relative">
            <div className="w-64 h-64 sm:w-80 sm:h-80 md:w-96 md:h-96 rounded-full bg-white/10 backdrop-blur-xl border border-white/20 p-8 shadow-[0_20px_50px_rgba(0,0,0,0.2)] relative animate-float-medium">
              <img 
                src={bannerImgSrc} 
                alt="Promo" 
                referrerPolicy="no-referrer"
                className="w-full h-full object-contain filter drop-shadow-2xl" 
              />
            </div>
          </div>

        </div>
      </section>
    );
  };

  const renderPopularBrands = () => {
    return (
      <section className="mt-32 animate-slide-up" id="section-popular-brands">
        <div className="text-center mb-10">
          <h2 className="font-display text-3xl font-black text-slate-900 tracking-tight">Partner Brands</h2>
        </div>

        <div className="grid grid-cols-2 sm:grid-cols-4 lg:grid-cols-8 gap-4">
          {brandsToUse.map((b) => (
            <div
              key={b.name}
              onClick={() => handleCategorySelect('All')}
              className="group bg-slate-50 border border-slate-100 rounded-3xl p-6 flex flex-col items-center justify-center transition-all duration-300 hover:bg-white hover:shadow-[0_15px_30px_rgba(0,0,0,0.06)] hover:-translate-y-1 active:scale-95 cursor-pointer h-32"
            >
              <div className="w-12 h-12 flex items-center justify-center mb-3">
                <img src={b.logo} alt={b.name} referrerPolicy="no-referrer" className="w-full h-full object-contain filter grayscale opacity-60 group-hover:grayscale-0 group-hover:opacity-100 transition-all duration-500" />
              </div>
              <span className="text-[10px] font-bold text-slate-500 uppercase tracking-widest group-hover:text-slate-900 transition-colors">
                {b.name}
              </span>
            </div>
          ))}
        </div>
      </section>
    );
  };

  const renderRecommended = () => {
    return (
      <section className="mt-32 animate-slide-up" id="section-recommended">
        <div className="flex items-end justify-between mb-10">
          <div>
            <h2 className="font-display text-4xl sm:text-5xl font-black text-slate-900 tracking-tight">For You</h2>
            <p className="text-sm text-slate-500 font-medium mt-3">Personalized curations based on your taste.</p>
          </div>
        </div>

        <div className="grid grid-cols-2 md:grid-cols-4 gap-4 sm:gap-6">
          {recommendedToUse.map((prod) => (
            <div key={prod.id} className="h-full">
              <PremiumProductCard
                product={prod}
                onAddToCart={onAddToCart}
                onQuickView={(id) => setCurrentView({ page: 'detail', productId: id })}
                inCartQty={getCartQuantity(prod.id)}
              />
            </div>
          ))}
        </div>
      </section>
    );
  };

  const renderRecentlyViewed = () => {
    return (
      <section className="mt-32 animate-slide-up" id="section-recently-viewed">
        <div className="flex flex-col sm:flex-row sm:items-end sm:justify-between gap-6 mb-10">
          <div>
            <h2 className="font-display text-4xl sm:text-5xl font-black text-slate-900 tracking-tight">Recently Viewed</h2>
          </div>

          <div className="flex items-center space-x-3">
            <button
              onClick={() => scrollContainer(recentlyViewedRef, 'left')}
              className="w-12 h-12 rounded-full border border-slate-200 bg-white flex items-center justify-center hover:bg-slate-900 hover:text-white hover:border-slate-900 transition-all duration-300 active:scale-95 shadow-sm"
            >
              <ChevronLeft className="w-5 h-5" />
            </button>
            <button
              onClick={() => scrollContainer(recentlyViewedRef, 'right')}
              className="w-12 h-12 rounded-full border border-slate-200 bg-white flex items-center justify-center hover:bg-slate-900 hover:text-white hover:border-slate-900 transition-all duration-300 active:scale-95 shadow-sm"
            >
              <ChevronRight className="w-5 h-5" />
            </button>
          </div>
        </div>

        <div 
          ref={recentlyViewedRef}
          className="flex overflow-x-auto gap-6 pb-6 scrollbar-none snap-x snap-mandatory px-2"
        >
          {recentlyViewedToUse.map((prod) => (
            <div key={prod.id} className="min-w-[300px] sm:min-w-[340px] max-w-[340px] snap-start shrink-0 transform transition-all duration-300">
              <PremiumProductCard
                product={prod}
                onAddToCart={onAddToCart}
                onQuickView={(id) => setCurrentView({ page: 'detail', productId: id })}
                inCartQty={getCartQuantity(prod.id)}
              />
            </div>
          ))}
        </div>
      </section>
    );
  };

  const renderWhyShop = () => {
    return (
      <section className="mt-32 bg-slate-50 rounded-[3rem] p-8 sm:p-16 animate-slide-up" id="section-why-shop">
        <div className="text-center max-w-xl mx-auto mb-16">
          <h2 className="font-display text-4xl font-black text-slate-900 tracking-tight">The OGhaitong Promise</h2>
          <p className="text-base text-slate-500 font-medium mt-4">Uncompromising quality and pristine customer satisfaction from checkout to delivery.</p>
        </div>

        <div className="grid grid-cols-1 md:grid-cols-3 gap-8">
          {featuresList.map((f, i) => (
            <div
              key={i}
              className="text-center group"
            >
              <div className="w-20 h-20 mx-auto rounded-full bg-white shadow-[0_10px_30px_rgba(0,0,0,0.05)] border border-slate-100 flex items-center justify-center text-3xl mb-6 group-hover:scale-110 group-hover:bg-slate-900 group-hover:text-white transition-all duration-500">
                {f.icon}
              </div>
              <h4 className="font-display font-black text-xl text-slate-900 mb-3">
                {f.title}
              </h4>
              <p className="text-sm text-slate-500 font-medium leading-relaxed max-w-xs mx-auto">
                {f.desc}
              </p>
            </div>
          ))}
        </div>
      </section>
    );
  };

  const renderCustomerReviews = () => {
    return (
      <section className="mt-32 animate-slide-up" id="section-reviews">
        <div className="flex flex-col sm:flex-row sm:items-end sm:justify-between gap-6 mb-10">
          <div>
            <h2 className="font-display text-4xl sm:text-5xl font-black text-slate-900 tracking-tight">Real Feedback</h2>
          </div>

          <div className="flex items-center space-x-3">
            <button
              onClick={() => scrollContainer(reviewsRef, 'left')}
              className="w-12 h-12 rounded-full border border-slate-200 bg-white flex items-center justify-center hover:bg-slate-900 hover:text-white transition-all duration-300 active:scale-95 shadow-sm"
            >
              <ChevronLeft className="w-5 h-5" />
            </button>
            <button
              onClick={() => scrollContainer(reviewsRef, 'right')}
              className="w-12 h-12 rounded-full border border-slate-200 bg-white flex items-center justify-center hover:bg-slate-900 hover:text-white transition-all duration-300 active:scale-95 shadow-sm"
            >
              <ChevronRight className="w-5 h-5" />
            </button>
          </div>
        </div>

        <div 
          ref={reviewsRef}
          className="flex overflow-x-auto gap-6 pb-8 scrollbar-none snap-x snap-mandatory px-2"
        >
          {reviewsToUse.map((rev) => (
            <div 
              key={rev.id} 
              className="min-w-[320px] sm:min-w-[420px] max-w-[420px] snap-start shrink-0 bg-white border border-slate-100 rounded-[2rem] p-8 flex flex-col justify-between hover:shadow-[0_20px_40px_rgba(0,0,0,0.06)] hover:-translate-y-2 transition-all duration-500"
            >
              <div className="space-y-6">
                <div className="flex items-center justify-between">
                  <div className="flex space-x-1 text-slate-900">
                    {[...Array(rev.rating)].map((_, i) => (
                      <Star key={i} className="w-4 h-4 fill-current" />
                    ))}
                  </div>
                  {rev.verified && (
                    <span className="flex items-center space-x-1 text-[10px] text-slate-900 bg-slate-100 font-bold px-3 py-1 rounded-full uppercase tracking-widest">
                      <CheckCircle className="w-3 h-3" />
                      <span>Verified</span>
                    </span>
                  )}
                </div>

                <p className="text-sm text-slate-600 leading-relaxed font-medium">
                  "{rev.text}"
                </p>
              </div>

              <div className="flex items-center space-x-4 mt-8">
                <div className="w-12 h-12 rounded-full overflow-hidden bg-slate-100">
                  <img src={rev.avatar} alt={rev.name} referrerPolicy="no-referrer" className="w-full h-full object-cover grayscale" />
                </div>
                <div>
                  <h5 className="text-sm font-black text-slate-900">{rev.name}</h5>
                  <p className="text-[10px] text-slate-400 font-bold uppercase tracking-widest mt-0.5">{rev.date}</p>
                </div>
              </div>
            </div>
          ))}
        </div>
      </section>
    );
  };

  const renderNewsletter = () => {
    return (
      <section className="mt-32 mb-16 relative animate-slide-up" id="section-newsletter">
        <div className="max-w-5xl mx-auto">
          <div className="rounded-[3rem] overflow-hidden bg-slate-900 p-10 sm:p-20 text-white flex flex-col md:flex-row items-center justify-between gap-12 shadow-[0_20px_60px_rgba(0,0,0,0.2)]">
            
            <div className="flex-1 space-y-4 text-center md:text-left">
              <h2 className="font-display text-4xl sm:text-5xl font-black tracking-tight">Stay in the Loop</h2>
              <p className="text-sm sm:text-base text-slate-400 font-medium leading-relaxed max-w-sm mx-auto md:mx-0">
                Get exclusive offers, new arrivals, and tech insights delivered directly to your inbox.
              </p>
            </div>

            <div className="flex-1 w-full max-w-md">
              {subscribed ? (
                <div className="py-4 bg-white/10 border border-white/20 text-white text-sm font-bold px-6 rounded-2xl flex items-center justify-center space-x-2 animate-fade-in backdrop-blur-md">
                  <CheckCircle className="w-5 h-5" />
                  <span>Welcome to the club.</span>
                </div>
              ) : (
                <form 
                  onSubmit={async (e) => {
                    e.preventDefault();
                    if (newsletterEmail.trim()) {
                      try {
                        await dbService.addSubscriber(newsletterEmail);
                        setSubscribed(true);
                        setNewsletterEmail('');
                      } catch (err: any) {
                        alert(err.message || 'Subscription failed');
                      }
                    }
                  }}
                  className="flex flex-col space-y-3"
                >
                  <div className="relative">
                    <Mail className="absolute left-5 top-1/2 -translate-y-1/2 w-5 h-5 text-slate-400" />
                    <input
                      type="email"
                      required
                      value={newsletterEmail}
                      onChange={(e) => setNewsletterEmail(e.target.value)}
                      placeholder="Enter your email address"
                      className="w-full bg-white/5 border border-white/10 rounded-full py-4 pl-14 pr-6 text-sm focus:border-white focus:ring-1 focus:ring-white outline-none text-white placeholder-slate-500 transition-all backdrop-blur-md"
                    />
                  </div>
                  <button
                    type="submit"
                    className="w-full bg-white hover:bg-slate-200 text-slate-900 font-black text-sm py-4 rounded-full active:scale-95 transition-all flex items-center justify-center space-x-2 cursor-pointer"
                  >
                    <span>Subscribe Now</span>
                    <ArrowRight className="w-4 h-4" />
                  </button>
                  <p className="text-[10px] text-slate-500 font-medium text-center mt-2">
                    You can unsubscribe at any time.
                  </p>
                </form>
              )}
            </div>
            
          </div>
        </div>
      </section>
    );
  };

  const sectionMap: Record<string, () => React.ReactNode> = {
    flash_sale: renderFlashSale,
    categories: renderCategories,
    todays_deals: renderTodaysDeals,
    new_arrivals: renderNewArrivals,
    best_sellers: renderBestSellers,
    trending_now: renderTrendingNow,
    promo_banner: renderPromoBanner,
    popular_brands: renderPopularBrands,
    recommended: renderRecommended,
    recently_viewed: renderRecentlyViewed,
    why_shop: renderWhyShop,
    customer_reviews: renderCustomerReviews,
    newsletter: renderNewsletter
  };

  return (
    <div className="py-8 animate-fade-in overflow-hidden max-w-[1400px] mx-auto relative">
      
      <style dangerouslySetInnerHTML={{__html: `
        @keyframes float-slow { 0%, 100% { transform: translateY(0px) rotate(0deg); } 50% { transform: translateY(-15px) rotate(2deg); } }
        @keyframes float-medium { 0%, 100% { transform: translateY(0px) rotate(0deg); } 50% { transform: translateY(-22px) rotate(-3deg); } }
        @keyframes slide-up-fade { from { opacity: 0; transform: translateY(40px); } to { opacity: 1; transform: translateY(0); } }
        @keyframes slide-in-right { from { opacity: 0; transform: translateX(30px); } to { opacity: 1; transform: translateX(0); } }
        @keyframes gradient-shift { 0% { background-position: 0% 50%; } 50% { background-position: 100% 50%; } 100% { background-position: 0% 50%; } }
        .animate-float-slow { animation: float-slow 7s ease-in-out infinite; }
        .animate-float-medium { animation: float-medium 5s ease-in-out infinite; }
        .animate-slide-up { animation: slide-up-fade 0.8s cubic-bezier(0.16, 1, 0.3, 1) forwards; opacity: 0; }
        .animate-slide-in { animation: slide-in-right 0.6s cubic-bezier(0.16, 1, 0.3, 1) forwards; }
        .animate-gradient-shift { animation: gradient-shift 8s ease infinite; }
      `}} />

      {/* DYNAMIC PRO HERO CAROUSEL */}
      <div className="relative mb-12 rounded-[2.5rem] overflow-hidden bg-slate-950 flex flex-col lg:flex-row items-center justify-between gap-12 shadow-[0_40px_100px_-20px_rgba(0,0,0,0.12)] min-h-[550px] border border-white/10 group">
        
        {/* Dynamic Background Elements */}
        <div className="absolute inset-0 bg-gradient-to-br from-violet-900/80 via-slate-900 to-cyan-900/80 z-0 transition-colors duration-1000" />
        <div className="absolute top-[-20%] left-[-10%] w-[60%] h-[120%] bg-gradient-to-br from-fuchsia-600/30 via-violet-600/20 to-transparent blur-[120px] animate-pulse z-0" />
        <div className="absolute bottom-[-20%] right-[-10%] w-[60%] h-[120%] bg-gradient-to-tl from-cyan-400/30 via-blue-600/20 to-transparent blur-[120px] animate-float-slow z-0" />
        <div className="absolute inset-0 bg-[url('https://www.transparenttextures.com/patterns/cubes.png')] opacity-20 mix-blend-overlay z-0"></div>

        {/* Carousel Navigation Arrows */}
        <button 
          onClick={() => setCurrentHeroSlide((prev) => (prev - 1 + heroSlides.length) % heroSlides.length)}
          className="absolute left-4 top-1/2 -translate-y-1/2 z-30 w-12 h-12 rounded-full bg-black/20 hover:bg-white/10 backdrop-blur-md border border-white/10 flex items-center justify-center text-white opacity-0 group-hover:opacity-100 transition-all duration-300"
        >
          <ChevronLeft className="w-6 h-6" />
        </button>
        <button 
          onClick={() => setCurrentHeroSlide((prev) => (prev + 1) % heroSlides.length)}
          className="absolute right-4 top-1/2 -translate-y-1/2 z-30 w-12 h-12 rounded-full bg-black/20 hover:bg-white/10 backdrop-blur-md border border-white/10 flex items-center justify-center text-white opacity-0 group-hover:opacity-100 transition-all duration-300"
        >
          <ChevronRight className="w-6 h-6" />
        </button>

        {/* Carousel Dots */}
        <div className="absolute bottom-6 left-1/2 -translate-x-1/2 z-30 flex space-x-2">
          {heroSlides.map((_, idx) => (
            <button
              key={idx}
              onClick={() => setCurrentHeroSlide(idx)}
              className={`w-2 h-2 rounded-full transition-all duration-300 ${
                currentHeroSlide === idx ? 'bg-white w-6' : 'bg-white/30 hover:bg-white/50'
              }`}
            />
          ))}
        </div>

        {/* Left Content - Typography & CTA (Keyed for re-animation) */}
        <div key={`content-${activeHero.id}`} className="relative z-10 flex-1 w-full p-8 sm:p-12 lg:p-16 space-y-8 animate-slide-in">
          <div className="inline-flex items-center space-x-2 bg-white/10 backdrop-blur-md border border-white/20 px-4 py-2 rounded-full shadow-xl cursor-default">
            <Flame className="w-4 h-4 text-rose-400 animate-pulse" />
            <span className="text-xs font-bold text-white tracking-widest uppercase">{activeHero.badge}</span>
          </div>

          <div className="space-y-4">
            <h1 className="font-display text-5xl sm:text-6xl lg:text-7xl font-black text-white tracking-tight leading-[1.1] drop-shadow-lg">
              {activeHero.titleMain} <br />
              <span className={`text-transparent bg-clip-text bg-gradient-to-r ${activeHero.gradientText} animate-gradient-shift bg-[length:200%_200%]`}>
                {activeHero.titleHighlight}
              </span>
            </h1>
            <p className="text-lg text-slate-300 font-medium max-w-md leading-relaxed">
              {activeHero.desc}
            </p>
          </div>

          <div className="flex flex-col sm:flex-row items-center gap-5 pt-2">
            <button
              onClick={() => {
                setSelectedCategory(activeHero.category);
                document.getElementById('catalog-section')?.scrollIntoView({ behavior: 'smooth' });
              }}
              className="w-full sm:w-auto bg-white text-slate-900 hover:bg-slate-100 px-8 py-4 rounded-full text-sm font-black flex items-center justify-center space-x-2 transition-transform active:scale-95 shadow-[0_10px_25px_rgba(255,255,255,0.2)]"
            >
              <span>Explore {activeHero.category}</span>
              <ArrowRight className="w-4 h-4" />
            </button>

            <div className="flex items-center space-x-4 bg-slate-900/50 backdrop-blur-md rounded-full px-5 py-3 border border-white/10">
              <div className="flex flex-col">
                <span className="text-[10px] text-slate-400 font-bold uppercase tracking-widest leading-none">Status</span>
                <span className="text-xl font-black text-rose-400 tracking-tighter drop-shadow-sm">{activeHero.priceLabel}</span>
              </div>
            </div>
          </div>
        </div>

        {/* Right Showcase - Floating Glass & Elements (Keyed for re-animation) */}
        <div key={`visuals-${activeHero.id}`} className="relative z-10 flex-1 flex justify-center items-center p-8 lg:p-16 w-full min-h-[400px] animate-fade-in">
           <div className="relative w-full max-w-md aspect-square">
             {/* Center Glass Display Sphere */}
             <div className="absolute inset-4 rounded-full bg-gradient-to-tr from-white/10 to-transparent backdrop-blur-2xl border border-white/20 shadow-[0_0_60px_rgba(0,0,0,0.4)] flex items-center justify-center overflow-hidden z-10 animate-float-medium">
               {imageError ? (
                  <div className="flex flex-col items-center">
                    {activeHero.fallbackIcon}
                    <span className="text-white/50 font-mono text-sm tracking-widest uppercase">{activeHero.category} PRO</span>
                  </div>
               ) : (
                  <img
                    src={activeHero.imageSrc}
                    onError={() => setImageError(true)}
                    alt={activeHero.titleMain}
                    className="w-3/4 h-3/4 object-contain filter drop-shadow-[0_20px_30px_rgba(0,0,0,0.8)] hover:scale-110 transition-transform duration-[800ms]"
                    referrerPolicy="no-referrer"
                  />
               )}
             </div>

             {/* Orbiting / Floating Badges from Data */}
             {activeHero.features[0] && (
               <div className="absolute top-[10%] right-[-5%] bg-slate-800/80 backdrop-blur-md border border-white/10 text-white px-4 py-3 rounded-2xl shadow-2xl animate-float-slow z-20 flex items-center gap-3">
                 <div className={`w-8 h-8 rounded-full ${activeHero.features[0].color} flex items-center justify-center`}>
                    {activeHero.features[0].icon}
                 </div>
                 <div>
                   <p className="text-xs font-black leading-none">{activeHero.features[0].title}</p>
                   <p className="text-[9px] text-slate-400 font-bold uppercase mt-1 tracking-wider">{activeHero.features[0].sub}</p>
                 </div>
               </div>
             )}

             {activeHero.features[1] && (
               <div className="absolute bottom-[10%] left-[-5%] bg-slate-800/80 backdrop-blur-md border border-white/10 text-white px-4 py-3 rounded-2xl shadow-2xl animate-float-medium z-20 flex items-center gap-3" style={{ animationDelay: '1s' }}>
                 <div className={`w-8 h-8 rounded-full ${activeHero.features[1].color} flex items-center justify-center`}>
                    {activeHero.features[1].icon}
                 </div>
                 <div>
                   <p className="text-xs font-black leading-none">{activeHero.features[1].title}</p>
                   <p className="text-[9px] text-slate-400 font-bold uppercase mt-1 tracking-wider">{activeHero.features[1].sub}</p>
                 </div>
               </div>
             )}
             
             {activeHero.features[2] && (
               <div className="absolute top-[60%] right-[-10%] bg-slate-800/80 backdrop-blur-md border border-white/10 text-white px-4 py-3 rounded-2xl shadow-2xl animate-float-slow z-20 flex items-center gap-3" style={{ animationDelay: '2s' }}>
                 <div className={`w-8 h-8 rounded-full ${activeHero.features[2].color} flex items-center justify-center`}>
                    {activeHero.features[2].icon}
                 </div>
                 <div>
                   <p className="text-xs font-black leading-none">{activeHero.features[2].title}</p>
                   <p className="text-[9px] text-slate-400 font-bold uppercase mt-1 tracking-wider">{activeHero.features[2].sub}</p>
                 </div>
               </div>
             )}
           </div>
        </div>
      </div>

      {/* Catalog Filters Bar */}
      <div id="catalog-section" className="mb-10 animate-slide-up" style={{ animationDelay: '0.2s' }}>
        <div className="flex flex-col md:flex-row md:items-end md:justify-between gap-6 pb-6">
          <div>
            <h2 className="font-display text-4xl sm:text-5xl font-black text-slate-900 tracking-tight">The Vault</h2>
            <p className="text-sm text-slate-500 font-medium mt-2">Showing {filteredProducts.length} Premium Essentials</p>
          </div>

          <div className="flex flex-wrap items-center gap-3 bg-white p-2 rounded-full border border-slate-200 shadow-sm">
            {/* Search Input */}
            <div className="relative w-full sm:w-56 group">
              <Search className="absolute left-4 top-1/2 -translate-y-1/2 w-4 h-4 text-slate-400 group-focus-within:text-slate-900 transition-colors" />
              <input
                type="text"
                value={search}
                onChange={(e) => setSearch(e.target.value)}
                placeholder="Search..."
                className="w-full pl-10 pr-4 py-2 text-sm bg-transparent outline-none transition-all text-slate-900 font-medium placeholder:font-normal"
              />
            </div>

            <div className="w-[1px] h-6 bg-slate-200 mx-1 hidden sm:block"></div>

            {/* Sort Dropdown */}
            <div className="flex items-center space-x-2 px-3 py-2 transition-colors">
              <SlidersHorizontal className="w-4 h-4 text-slate-500" />
              <select
                value={sortBy}
                onChange={(e) => setSortBy(e.target.value)}
                className="text-sm font-bold bg-transparent outline-none text-slate-900 cursor-pointer"
              >
                <option value="featured">Featured</option>
                <option value="price-low">Price: Low to High</option>
                <option value="price-high">Price: High to Low</option>
              </select>
            </div>
          </div>
        </div>

        {/* Categories Pills */}
        <div className="flex overflow-x-auto py-2 scrollbar-none gap-2 px-1">
          {categories.map((category) => (
            <button
              key={category}
              onClick={() => setSelectedCategory(category)}
              className={`px-5 py-2.5 rounded-full text-xs font-bold whitespace-nowrap transition-all duration-300 active:scale-95 ${
                selectedCategory === category
                  ? 'bg-slate-900 text-white shadow-md'
                  : 'bg-white text-slate-600 hover:text-slate-900 border border-slate-200 hover:border-slate-400 hover:bg-slate-50'
              }`}
            >
              {category}
            </button>
          ))}
        </div>
      </div>

      {/* Catalog Grid */}
      {filteredProducts.length === 0 ? (
        <div className="text-center py-20 bg-white rounded-3xl border border-slate-200 shadow-sm animate-slide-up">
          <div className="w-16 h-16 bg-slate-100 rounded-full flex items-center justify-center mx-auto mb-4">
            <Search className="w-8 h-8 text-slate-400" />
          </div>
          <h3 className="text-xl font-black text-slate-900">No matches found</h3>
          <p className="text-slate-500 font-medium mt-2">Adjust your filters to discover more items.</p>
          <button
            onClick={() => { setSearch(''); setSelectedCategory('All'); }}
            className="mt-6 px-6 py-2.5 bg-slate-900 text-white text-sm font-bold rounded-full hover:bg-slate-800 transition-colors"
          >
            Clear all filters
          </button>
        </div>
      ) : (
        <div className="grid grid-cols-2 lg:grid-cols-4 gap-4 sm:gap-6 animate-slide-up" style={{ animationDelay: '0.3s' }}>
          {filteredProducts.map((product) => {
            const inCartQty = getCartQuantity(product.id);
            return (
              <div key={product.id} className="h-full transform transition-all duration-300 hover:-translate-y-2">
                <PremiumProductCard
                  product={product}
                  onAddToCart={onAddToCart}
                  onQuickView={(id) => setCurrentView({ page: 'detail', productId: id })}
                  inCartQty={inCartQty}
                />
              </div>
            );
          })}
        </div>
      )}

      {/* Dynamic Ordered Sections from Website Settings */}
      {dbSettings?.section_order ? (
        dbSettings.section_order.map((secName: string) => {
          const isVisible = dbSettings.section_visibility?.[secName] !== false;
          if (!isVisible) return null;
          const renderer = sectionMap[secName];
          return renderer ? <React.Fragment key={secName}>{renderer()}</React.Fragment> : null;
        })
      ) : (
        // fallback default sequence
        <>
          {renderFlashSale()}
          {renderCategories()}
          {renderTodaysDeals()}
          {renderNewArrivals()}
          {renderBestSellers()}
          {renderTrendingNow()}
          {renderPromoBanner()}
          {renderPopularBrands()}
          {renderRecommended()}
          {renderRecentlyViewed()}
          {renderWhyShop()}
          {renderCustomerReviews()}
          {renderNewsletter()}
        </>
      )}

      {/* GLOBAL CHATBOT WIDGET */}
      <div className="fixed bottom-6 right-6 z-50 flex flex-col items-end">
        {/* Chat Window */}
        {isChatOpen && (
          <div 
            ref={chatWindowRef}
            style={chatPosition ? {
              position: 'fixed',
              left: `${chatPosition.x}px`,
              top: `${chatPosition.y}px`,
              bottom: 'auto',
              right: 'auto',
              margin: 0
            } : undefined}
            className="mb-4 w-80 sm:w-96 bg-slate-950 border border-white/10 rounded-2xl shadow-[0_20px_50px_rgba(0,0,0,0.5)] overflow-hidden flex flex-col animate-slide-up origin-bottom-right"
          >
            {/* Header */}
            <div 
              onMouseDown={handleMouseDown}
              onTouchStart={handleTouchStart}
              className="bg-gradient-to-r from-violet-600 to-cyan-500 p-4 flex items-center justify-between cursor-move select-none"
            >
              <div className="flex items-center space-x-2">
                <div className="relative">
                  <div className="w-8 h-8 rounded-full bg-slate-900 border border-cyan-400 flex items-center justify-center font-extrabold text-cyan-400 text-xs shadow-lg">
                    OG
                  </div>
                  <span className="absolute bottom-0 right-0 w-2 h-2 bg-green-500 border border-slate-950 rounded-full animate-pulse"></span>
                </div>
                <div>
                  <h3 className="font-bold text-white text-xs leading-none">Oghaitong</h3>
                  <span className="text-[10px] text-cyan-200/90 font-medium">Online AI Assistant</span>
                </div>
              </div>
              <button 
                onClick={() => setIsChatOpen(false)} 
                className="text-white/80 hover:text-white transition-colors p-1 rounded-full hover:bg-white/10"
              >
                <Plus className="w-5 h-5 transform rotate-45" />
              </button>
            </div>

            {/* Message Area */}
            <div className="h-80 p-4 overflow-y-auto bg-slate-900/50 flex flex-col space-y-3 scrollbar-thin scrollbar-thumb-slate-700">
              {chatMessages.map((msg, idx) => {
                const isUser = msg.role === 'user';
                
                // Helper to render simple formatted paragraphs and bullets
                const renderFormattedText = (text: string) => {
                  const lines = text.split('\n');
                  return lines.map((line, i) => {
                    const isBullet = line.trim().startsWith('•');
                    let content = line;
                    if (isBullet) {
                      content = line.trim().substring(1).trim();
                    }
                    
                    const parts = content.split('**');
                    const parsedLine = parts.map((part, index) => {
                      if (index % 2 === 1) {
                        return <strong key={index} className="font-extrabold text-cyan-300">{part}</strong>;
                      }
                      return part;
                    });

                    if (isBullet) {
                      return (
                        <div key={i} className="flex items-start gap-1.5 my-1 ml-1 text-slate-300">
                          <span className="text-cyan-400 shrink-0 mt-1 text-xs">•</span>
                          <span className="text-sm leading-relaxed">{parsedLine}</span>
                        </div>
                      );
                    }
                    
                    return (
                      <p key={i} className="leading-relaxed min-h-[0.5rem]">
                        {parsedLine}
                      </p>
                    );
                  });
                };

                return (
                  <div 
                    key={idx} 
                    className={`max-w-[85%] rounded-2xl px-4 py-2.5 text-sm ${
                      isUser 
                        ? 'bg-cyan-500 text-slate-950 self-end rounded-tr-sm font-semibold' 
                        : 'bg-slate-800 text-slate-200 self-start border border-slate-700 rounded-tl-sm'
                    }`}
                  >
                    {isUser ? (
                      <p className="leading-relaxed">{msg.text}</p>
                    ) : (
                      <div className="space-y-1">
                        {renderFormattedText(msg.text)}
                      </div>
                    )}
                  </div>
                );
              })}
              {isBotTyping && (
                <div className="bg-slate-800 text-slate-400 self-start border border-slate-700 rounded-2xl rounded-tl-sm px-4 py-2 text-xs flex space-x-1 items-center">
                  <span className="w-1.5 h-1.5 bg-slate-400 rounded-full animate-bounce"></span>
                  <span className="w-1.5 h-1.5 bg-slate-400 rounded-full animate-bounce" style={{ animationDelay: '0.1s' }}></span>
                  <span className="w-1.5 h-1.5 bg-slate-400 rounded-full animate-bounce" style={{ animationDelay: '0.2s' }}></span>
                </div>
              )}
              {/* Dummy auto-scroll anchor */}
              <div ref={chatBottomRef} />
            </div>

            {/* Quick Replies list - Only visible after user has sent their first message */}
            {chatMessages.some(m => m.role === 'user') && quickReplies && quickReplies.length > 0 && (
              <div className="px-4 pb-3 pt-2 flex flex-col gap-2 max-h-48 overflow-y-auto bg-slate-950/60 border-t border-white/10 scrollbar-thin scrollbar-thumb-slate-700">
                {quickReplies.map((reply, ridx) => (
                  <button
                    key={ridx}
                    type="button"
                    onClick={() => handleQuickReplyClick(reply)}
                    className="w-full text-left text-xs bg-slate-900 hover:bg-cyan-500/10 border border-slate-800 hover:border-cyan-500/30 text-cyan-400 hover:text-white px-3 py-2.5 rounded-xl transition-all duration-200 cursor-pointer shadow-sm font-semibold flex items-center justify-between"
                  >
                    <span>{reply}</span>
                    <span className="text-cyan-500/40 text-[10px]">➔</span>
                  </button>
                ))}
              </div>
            )}

            {/* Input Area */}
            <form onSubmit={handleSendMessage} className="p-3 bg-slate-950 border-t border-white/10 flex items-center space-x-2">
              <input
                type="text"
                value={chatInput}
                onChange={(e) => setChatInput(e.target.value)}
                placeholder="Ask Oghaitong a question..."
                className="flex-1 bg-slate-900 border border-slate-800 text-white text-sm rounded-full px-4 py-2 focus:outline-none focus:border-cyan-500 transition-colors placeholder:text-slate-500"
              />
              <button 
                type="submit" 
                disabled={isBotTyping || !chatInput.trim()} 
                className="w-9 h-9 rounded-full bg-cyan-500 text-slate-950 flex items-center justify-center hover:bg-cyan-400 disabled:opacity-50 disabled:cursor-not-allowed transition-colors shrink-0"
              >
                <Send className="w-4 h-4 ml-0.5" />
              </button>
            </form>
          </div>
        )}

        {/* Floating Welcome Bubble */}
        <div 
          className={`absolute bottom-16 right-0 mr-2 mb-2 w-72 bg-gradient-to-r from-slate-900/95 to-slate-950/95 backdrop-blur-xl border border-cyan-500/30 rounded-2xl p-4 shadow-[0_10px_30px_rgba(6,182,212,0.25)] text-left flex items-start gap-3 transition-all duration-500 ease-out z-50 hover:-translate-y-1 ${
            showWelcomeBubble && !isChatOpen
              ? 'opacity-100 translate-y-0 scale-100' 
              : 'opacity-0 translate-y-4 scale-90 pointer-events-none'
          }`}
        >
          {/* Pulsing indicator */}
          <div className="absolute -top-1 -left-1 w-3 h-3 rounded-full bg-cyan-400 animate-ping" />
          <div className="absolute -top-1 -left-1 w-3 h-3 rounded-full bg-cyan-500" />
          
          <div className="w-8 h-8 rounded-full bg-gradient-to-tr from-violet-600 to-cyan-400 flex items-center justify-center shrink-0 font-extrabold text-white text-xs shadow-md">
            🤖
          </div>
          <div className="flex-1">
            <h4 className="text-xs font-black text-white leading-tight">Oghaitong AI</h4>
            <p className="text-[11px] text-slate-300 font-medium mt-1 leading-normal">
              👋 Need shopping advice or looking for the perfect gear? Ask me anything!
            </p>
          </div>
          {/* Close button for the bubble */}
          <button 
            type="button"
            onClick={(e) => {
              e.stopPropagation();
              setShowWelcomeBubble(false);
            }}
            className="text-slate-400 hover:text-white transition-colors"
          >
            <X className="w-3.5 h-3.5" />
          </button>
          
          {/* Speech bubble tail */}
          <div className="absolute bottom-[-6px] right-6 w-3 h-3 bg-slate-950 border-r border-b border-cyan-500/30 transform rotate-45" />
        </div>

        {/* Floating Action Button */}
        <button
          onClick={() => setIsChatOpen(!isChatOpen)}
          className="w-14 h-14 rounded-full bg-gradient-to-r from-violet-600 to-cyan-500 text-white shadow-[0_10px_25px_rgba(34,211,238,0.4)] hover:shadow-[0_15px_35px_rgba(139,92,246,0.5)] flex items-center justify-center transition-all duration-300 hover:scale-110 active:scale-95"
        >
          {isChatOpen ? <Plus className="w-6 h-6 transform rotate-45" /> : <MessageSquare className="w-6 h-6" />}
        </button>
      </div>

    </div>
  );
}