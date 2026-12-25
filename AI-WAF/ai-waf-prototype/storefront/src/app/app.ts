import { HttpErrorResponse, HttpResponse } from '@angular/common/http';
import { Component, computed, signal } from '@angular/core';
import { FormsModule } from '@angular/forms';
import { Observable } from 'rxjs';
import { StoreApiService } from './store-api.service';

interface Product {
  id: number;
  name: string;
  category: string;
  price: number;
  rating: number;
  reviews: number;
  badge?: string;
  image: string;
  color: string;
}

interface CartLine {
  product: Product;
  quantity: number;
}

interface Review {
  name: string;
  product: string;
  rating: number;
  text: string;
}

type AttackKind = 'SQLi' | 'XSS' | 'Path Traversal';

interface WafResult {
  status: number;
  decision: string;
  category: string;
  latency: number;
  wafLatency: number | null;
  probability: number | null;
  decisionSource: string;
  fallbackUsed: boolean;
  body: string;
  requestId: string;
}

const PRODUCTS: Product[] = [
  {
    id: 1,
    name: 'Tai nghe Studio One',
    category: 'Âm thanh',
    price: 2490000,
    rating: 4.9,
    reviews: 128,
    badge: 'Bán chạy',
    image:
      'https://images.unsplash.com/photo-1505740420928-5e560c06d30e?auto=format&fit=crop&w=900&q=85',
    color: 'sand',
  },
  {
    id: 2,
    name: 'Máy ảnh Film Mini',
    category: 'Công nghệ',
    price: 3890000,
    rating: 4.8,
    reviews: 86,
    badge: 'Mới',
    image:
      'https://images.unsplash.com/photo-1516035069371-29a1b244cc32?auto=format&fit=crop&w=900&q=85',
    color: 'sage',
  },
  {
    id: 3,
    name: 'Đèn bàn Aura',
    category: 'Không gian sống',
    price: 1290000,
    rating: 4.7,
    reviews: 54,
    image:
      'https://images.unsplash.com/photo-1507473885765-e6ed057f782c?auto=format&fit=crop&w=900&q=85',
    color: 'rose',
  },
  {
    id: 4,
    name: 'Loa không dây Pebble',
    category: 'Âm thanh',
    price: 1790000,
    rating: 4.9,
    reviews: 211,
    badge: 'Yêu thích',
    image:
      'https://images.unsplash.com/photo-1608043152269-423dbba4e7e1?auto=format&fit=crop&w=900&q=85',
    color: 'blue',
  },
  {
    id: 5,
    name: 'Đồng hồ Minimal',
    category: 'Phụ kiện',
    price: 2190000,
    rating: 4.6,
    reviews: 73,
    image:
      'https://images.unsplash.com/photo-1523275335684-37898b6baf30?auto=format&fit=crop&w=900&q=85',
    color: 'sand',
  },
  {
    id: 6,
    name: 'Ghế Lounge Form',
    category: 'Không gian sống',
    price: 4590000,
    rating: 4.8,
    reviews: 42,
    image:
      'https://images.unsplash.com/photo-1503602642458-232111445657?auto=format&fit=crop&w=900&q=85',
    color: 'sage',
  },
  {
    id: 7,
    name: 'Tai nghe Cloud',
    category: 'Âm thanh',
    price: 3190000,
    rating: 4.8,
    reviews: 97,
    image:
      'https://images.unsplash.com/photo-1546435770-a3e426bf472b?auto=format&fit=crop&w=900&q=85',
    color: 'rose',
  },
  {
    id: 8,
    name: 'Túi Everyday',
    category: 'Phụ kiện',
    price: 1590000,
    rating: 4.7,
    reviews: 61,
    badge: 'Chất liệu mới',
    image:
      'https://images.unsplash.com/photo-1548036328-c9fa89d128fa?auto=format&fit=crop&w=900&q=85',
    color: 'blue',
  },
];

const ATTACK_EXAMPLES: Record<AttackKind, string> = {
  SQLi: "' OR '1'='1--",
  XSS: '<script>demo</script>',
  'Path Traversal': '../../../../etc/passwd',
};

@Component({
  imports: [FormsModule],
  selector: 'app-root',
  styleUrl: './app.css',
  templateUrl: './app.html',
})
export class App {
  readonly products = PRODUCTS;
  readonly categories = ['Tất cả', 'Âm thanh', 'Công nghệ', 'Không gian sống', 'Phụ kiện'];
  readonly cart = signal<CartLine[]>([]);
  readonly cartOpen = signal(false);
  readonly loginOpen = signal(false);
  readonly signedInAs = signal('');
  readonly activeCategory = signal('Tất cả');
  readonly searchInput = signal('');
  readonly searchTerm = signal('');
  readonly busy = signal(false);
  readonly notice = signal('');
  readonly lastResult = signal<WafResult | null>(null);
  readonly attackKind = signal<AttackKind>('SQLi');
  readonly attackPayload = signal(ATTACK_EXAMPLES.SQLi);
  readonly loginUsername = signal('');
  readonly loginPassword = signal('');
  readonly reviewText = signal('');
  readonly reviewRating = signal(5);
  readonly reviewMessage = signal('');
  readonly cartCount = computed(() =>
    this.cart().reduce((total, line) => total + line.quantity, 0),
  );
  readonly cartTotal = computed(() =>
    this.cart().reduce((total, line) => total + line.product.price * line.quantity, 0),
  );
  readonly filteredProducts = computed(() => {
    const query = this.searchTerm().trim().toLocaleLowerCase('vi');
    const category = this.activeCategory();
    return this.products.filter((product) => {
      const matchesCategory = category === 'Tất cả' || product.category === category;
      const matchesSearch =
        !query ||
        `${product.name} ${product.category}`.toLocaleLowerCase('vi').includes(query);
      return matchesCategory && matchesSearch;
    });
  });
  readonly reviews = signal<Review[]>([
    {
      name: 'Minh Anh',
      product: 'Tai nghe Studio One',
      rating: 5,
      text: 'Âm thanh rất trong, đeo lâu vẫn thoải mái. Đóng gói cũng chỉn chu nữa!',
    },
    {
      name: 'Quốc Bảo',
      product: 'Đèn bàn Aura',
      rating: 5,
      text: 'Ánh sáng dịu, góc làm việc của mình trông khác hẳn. Rất đáng tiền.',
    },
  ]);

  constructor(private readonly api: StoreApiService) {}

  formatPrice(price: number): string {
    return new Intl.NumberFormat('vi-VN').format(price) + '₫';
  }

  formatProbability(probability: number): string {
    return `${(probability * 100).toFixed(1)}%`;
  }

  selectCategory(category: string): void {
    this.activeCategory.set(category);
  }

  search(): void {
    const query = this.searchInput().trim();
    this.searchTerm.set(query);
    this.runRequest(this.api.search(query));
  }

  clearSearch(): void {
    this.searchInput.set('');
    this.searchTerm.set('');
    this.activeCategory.set('Tất cả');
  }

  addToCart(product: Product): void {
    this.cart.update((lines) => {
      const existing = lines.find((line) => line.product.id === product.id);
      if (existing) {
        return lines.map((line) =>
          line.product.id === product.id ? { ...line, quantity: line.quantity + 1 } : line,
        );
      }
      return [...lines, { product, quantity: 1 }];
    });
    this.notice.set(`${product.name} đã được thêm vào giỏ`);
  }

  changeQuantity(productId: number, change: number): void {
    this.cart.update((lines) =>
      lines
        .map((line) =>
          line.product.id === productId
            ? { ...line, quantity: line.quantity + change }
            : line,
        )
        .filter((line) => line.quantity > 0),
    );
  }

  openLogin(): void {
    this.loginOpen.set(true);
  }

  signIn(): void {
    const username = this.loginUsername().trim();
    this.runRequest(
      this.api.login(username, this.loginPassword()),
      () => {
        this.signedInAs.set(username || 'Khách hàng');
        this.loginOpen.set(false);
        this.loginPassword.set('');
        this.notice.set('Đăng nhập demo thành công');
      },
    );
  }

  submitReview(): void {
    const text = this.reviewText().trim();
    if (!text) {
      this.reviewMessage.set('Hãy nhập nội dung đánh giá trước nhé.');
      return;
    }

    this.reviewMessage.set('');
    this.runRequest(this.api.submitReview(text), () => {
      this.reviews.update((reviews) => [
        {
          name: this.signedInAs() || 'Khách hàng',
          product: 'Đơn hàng gần đây',
          rating: this.reviewRating(),
          text,
        },
        ...reviews,
      ]);
      this.reviewText.set('');
      this.notice.set('Cảm ơn bạn đã gửi đánh giá!');
    });
  }

  setAttackKind(value: string): void {
    if (value === 'SQLi' || value === 'XSS' || value === 'Path Traversal') {
      this.attackKind.set(value);
      this.attackPayload.set(ATTACK_EXAMPLES[value]);
    }
  }

  runAttackDemo(): void {
    const payload = this.attackPayload();
    let request: Observable<HttpResponse<string>>;
    if (this.attackKind() === 'SQLi') {
      request = this.api.login(payload, 'demo');
    } else if (this.attackKind() === 'XSS') {
      request = this.api.submitReview(payload);
    } else {
      request = this.api.viewDocument(payload);
    }
    this.runRequest(request);
  }

  private runRequest(
    request: Observable<HttpResponse<string>>,
    onSuccess?: () => void,
  ): void {
    this.busy.set(true);
    const startedAt = performance.now();
    request.subscribe({
      next: (response) => {
        const body = response.body ?? '';
        this.lastResult.set({
          status: response.status,
          decision: response.headers.get('X-WAF-Decision') ?? 'ALLOW',
          category: this.getCategory(body),
          latency: Math.round((performance.now() - startedAt) * 100) / 100,
          wafLatency: this.getNumberHeader(response, 'X-WAF-Latency-Ms'),
          probability: this.getNumberHeader(response, 'X-WAF-Score'),
          decisionSource: response.headers.get('X-WAF-Source') ?? '',
          fallbackUsed: response.headers.get('X-WAF-Fallback') === 'true',
          body,
          requestId: response.headers.get('X-WAF-Request-ID') ?? '',
        });
        this.busy.set(false);
        onSuccess?.();
      },
      error: (error: unknown) => {
        const latency = Math.round((performance.now() - startedAt) * 100) / 100;
        if (error instanceof HttpErrorResponse) {
          const body = typeof error.error === 'string' ? error.error : JSON.stringify(error.error);
          this.lastResult.set({
            status: error.status,
            decision:
              error.headers.get('X-WAF-Decision') ?? (error.status === 403 ? 'BLOCK' : 'ERROR'),
            category: this.getCategory(body),
            latency,
            wafLatency: this.getNumberHeader(error, 'X-WAF-Latency-Ms'),
            probability: this.getNumberHeader(error, 'X-WAF-Score'),
            decisionSource: error.headers.get('X-WAF-Source') ?? '',
            fallbackUsed: error.headers.get('X-WAF-Fallback') === 'true',
            body,
            requestId: error.headers.get('X-WAF-Request-ID') ?? '',
          });
        } else {
          this.lastResult.set({
            status: 0,
            decision: 'ERROR',
            category: '',
            latency,
            wafLatency: null,
            probability: null,
            decisionSource: '',
            fallbackUsed: false,
            body: error instanceof Error ? error.message : 'Không thể gửi yêu cầu.',
            requestId: '',
          });
        }
        this.busy.set(false);
      },
    });
  }

  private getCategory(body: string): string {
    try {
      const parsed: unknown = JSON.parse(body);
      if (typeof parsed === 'object' && parsed !== null && 'category' in parsed) {
        const category = (parsed as { category?: unknown }).category;
        return typeof category === 'string' ? category : '';
      }
    } catch {
      return '';
    }
    return '';
  }

  private getNumberHeader(response: HttpResponse<string> | HttpErrorResponse, name: string): number | null {
    const value = response.headers.get(name);
    if (value === null) return null;
    const parsed = Number(value);
    return Number.isFinite(parsed) ? parsed : null;
  }
}
