import { HttpClient, HttpResponse } from '@angular/common/http';
import { Injectable } from '@angular/core';
import { Observable } from 'rxjs';

@Injectable({ providedIn: 'root' })
export class StoreApiService {
  constructor(private readonly http: HttpClient) {}

  search(query: string): Observable<HttpResponse<string>> {
    return this.http.get(`/api/search?q=${encodeURIComponent(query)}`, {
      observe: 'response',
      responseType: 'text',
    });
  }

  login(username: string, password: string): Observable<HttpResponse<string>> {
    return this.http.post(
      '/api/login',
      { username, password },
      { observe: 'response', responseType: 'text' },
    );
  }

  submitReview(review: string): Observable<HttpResponse<string>> {
    return this.http.post(
      '/api/reviews',
      { review },
      { observe: 'response', responseType: 'text' },
    );
  }

  viewDocument(file: string): Observable<HttpResponse<string>> {
    return this.http.get(`/api/document?file=${encodeURIComponent(file)}`, {
      observe: 'response',
      responseType: 'text',
    });
  }
}
