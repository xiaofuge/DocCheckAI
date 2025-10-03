import axios from 'axios';

// 类型定义
export interface Document {
  id: string;
  filename: string;
  document_type: 'manual' | 'regulation';
  status: 'uploaded' | 'processing' | 'processed' | 'error';
  file_size: number;
  upload_time: string;
  content?: string;
}

export interface ComplianceIssue {
  category: string;
  level: 'high' | 'medium' | 'low';
  description: string;
  regulation_reference?: string;
  suggestion?: string;
}

export interface ComplianceCheckResult {
  id: string;
  manual_id: string;
  regulation_ids: string[];
  summary: string;
  issues: ComplianceIssue[];
  check_time: string;
  check_id?: string;
  status?: string;
}

export interface ComplianceCheck {
  id: string;
  status: 'completed' | 'pending' | 'error';
  issues_count: number;
  summary: string;
  check_time: string;
}

// 后端合规检查返回（与当前后端实现对齐）
export interface BackendCheckResponse {
  check_id: string;
  manual_id?: string;
  regulation_ids?: string[];
  status: 'completed' | 'processing' | 'error';
  summary?: string;
  issues?: ComplianceIssue[];
}

// 法规列表响应（由后端 /api/regulations 返回）
export interface RegulationListResponse {
  regulations: any[];
}

// 上传说明书响应（由后端 /api/manuals/upload 返回）
export interface UploadManualResponse {
  success: boolean;
  message?: string;
  data: {
    id: string;
    title?: string;
    filename?: string;
    file_size?: number;
    chunks_count?: number;
    status?: string;
  };
}

// 通用上传响应（由 /api/upload 返回）
export interface UploadDocumentResponse {
  id: string;
  filename: string;
  document_type: string;
  status: string;
  message: string;
}

// 创建 axios 实例
const api = axios.create({
  baseURL: process.env.REACT_APP_API_BASE_URL || 'http://localhost:8000',
  timeout: parseInt(process.env.REACT_APP_API_TIMEOUT || '30000'),
  headers: {
    'Content-Type': 'application/json',
  },
});

// 请求拦截器
api.interceptors.request.use(
  (config) => {
    return config;
  },
  (error) => {
    return Promise.reject(error);
  }
);

// 响应拦截器
api.interceptors.response.use(
  (response) => {
    return response.data;
  },
  (error) => {
    console.error('API Error:', error);
    return Promise.reject(error);
  }
);

// 文档相关API
export const documentAPI = {
  // 上传文档（通用）
  upload: (formData: FormData) => {
    return api.post('/api/upload', formData, {
      headers: {
        'Content-Type': 'multipart/form-data',
      },
    }) as unknown as Promise<UploadDocumentResponse>;
  },

  // 上传法规文档
  uploadRegulationDocument: (formData: FormData) => {
    return api.post('/api/vector/upload-regulation', formData, {
      headers: {
        'Content-Type': 'multipart/form-data',
      },
    });
  },

  // 验证法规文档
  validateRegulationDocument: (formData: FormData) => {
    return api.post('/api/vector/validate-regulation-document', formData, {
      headers: {
        'Content-Type': 'multipart/form-data',
      },
    });
  },

  // 批量上传法规文档
  batchUploadRegulations: (formData: FormData) => {
    return api.post('/api/vector/batch-upload-regulations', formData, {
      headers: {
        'Content-Type': 'multipart/form-data',
      },
    });
  },

  // 获取文档状态
  getDocumentStatus: (documentType: string, documentId: string) => {
    return api.get(`/api/vector/document-status/${documentType}/${documentId}`);
  },

  // 获取处理系统健康状态
  getProcessingHealth: () => {
    return api.get('/api/vector/processing-health');
  },

  // 获取文档列表
  list: () => {
    return api.get('/api/documents');
  },

  // 删除文档
  delete: (documentId: string) => {
    return api.delete(`/api/documents/${documentId}`);
  },

  // 获取文档详情
  get: (documentId: string) => {
    return api.get(`/api/documents/${documentId}`);
  },

  // 法规管理相关API
  // 获取法规列表
  getRegulations: () => {
    return api.get('/api/regulations') as unknown as Promise<RegulationListResponse>;
  },

  // 创建新法规
  createRegulation: (regulationData: any) => {
    return api.post('/api/regulations', regulationData);
  },

  // 删除法规
  deleteRegulation: (regulationId: string) => {
    return api.delete(`/api/regulations/${regulationId}`);
  },

  // 获取法规详情
  getRegulation: (regulationId: string) => {
    return api.get(`/api/regulations/${regulationId}`);
  },

  // 更新法规信息
  updateRegulation: (regulationId: string, regulationData: any) => {
    return api.put(`/api/regulations/${regulationId}`, regulationData);
  },

  // 产品说明书管理相关API
  // 获取产品说明书列表
  getManuals: () => {
    return api.get('/api/manuals');
  },

  // 上传产品说明书
  uploadManual: (formData: FormData) => {
    return api.post('/api/manuals/upload', formData, {
      headers: {
        'Content-Type': 'multipart/form-data',
      },
    }) as unknown as Promise<UploadManualResponse>;
  },

  // 验证产品说明书文档
  validateManualDocument: (formData: FormData) => {
    return api.post('/api/manuals/validate', formData, {
      headers: {
        'Content-Type': 'multipart/form-data',
      },
    });
  },

  // 删除产品说明书
  deleteManual: (manualId: string) => {
    return api.delete(`/api/manuals/${manualId}`);
  },

  // 获取产品说明书详情
  getManual: (manualId: string) => {
    return api.get(`/api/manuals/${manualId}`);
  },

  // 更新产品说明书信息
  updateManual: (manualId: string, manualData: any) => {
    return api.put(`/api/manuals/${manualId}`, manualData);
  },
};

// 合规检查相关API
export const complianceAPI = {
  // 执行合规检查（基于已上传的manual和regulation IDs）
  check: (manualId: string, regulationIds: string[], pageRange?: { start?: number; end?: number }): Promise<BackendCheckResponse> => {
    // 使用真实LLM后端路由（由 backend/app/api/documents.py 提供）
    return api.post('/api/check-compliance', {
      manual_id: manualId,
      regulation_ids: regulationIds,
      start_page: pageRange?.start,
      end_page: pageRange?.end,
    }) as unknown as Promise<BackendCheckResponse>;
  },

  // 获取检查历史
  history: () => {
    return api.get('/api/compliance-checks');
  },

  // 获取检查列表
  listChecks: () => {
    return api.get('/api/compliance-checks');
  },

  // 获取检查详情
  getCheck: (checkId: string) => {
    return api.get(`/api/compliance-checks/${checkId}`);
  },

  // 获取检查结果详情
  getResult: (checkId: string) => {
    return api.get(`/api/compliance-checks/${checkId}`);
  },

  // 导出检查报告
  exportReport: (checkId: string, format: 'pdf' | 'excel' = 'pdf') => {
    // 若后端提供导出路由，可在此替换
    return api.get(`/api/compliance-checks/${checkId}/export`, {
      params: { format },
      responseType: 'blob',
    });
  },
};

// 健康检查API
export const healthAPI = {
  check: () => {
    return api.get('/health');
  },
};

export default api;
