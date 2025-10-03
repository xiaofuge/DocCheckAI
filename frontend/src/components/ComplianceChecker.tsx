import React, { useState, useEffect } from 'react';
import {
  Card,
  Upload,
  Button,
  message,
  Space,
  Progress,
  Typography,
  Alert,
  List,
  Tag,
  Modal,
  Divider,
  Row,
  Col,
  Statistic,
  InputNumber,
  Select,
} from 'antd';
import {
  InboxOutlined,
  ExclamationCircleOutlined,
  InfoCircleOutlined,
  SearchOutlined,
  DownloadOutlined,
  EyeOutlined,
} from '@ant-design/icons';
import type { UploadProps, UploadFile } from 'antd';
import { documentAPI, complianceAPI } from '../services/api';

const { Dragger } = Upload;
const { Title, Text } = Typography;

interface ComplianceCheckerProps {
  onCheckComplete?: () => void;
}

interface RegulationInfo {
  id: string;
  title: string;
  category: string;
  source: string;
  document_count: number;
  status: 'active' | 'inactive';
}

interface ComplianceResult {
  check_id: string;
  overall_score: number;
  status: 'completed' | 'processing' | 'error';
  summary: string;
  issues: ComplianceIssue[];
  regulation_matches: RegulationMatch[];
  processing_time: number;
  document_info: {
    name: string;
    size_mb: number;
    pages: number;
  };
}

interface ComplianceIssue {
  id: string;
  type: 'critical' | 'major' | 'minor' | 'info';
  category: string;
  title: string;
  description: string;
  regulation_reference: string;
  page_number?: number;
  suggestion: string;
  confidence: number;
}

interface RegulationMatch {
  regulation_id: string;
  regulation_title: string;
  matched_sections: number;
  relevance_score: number;
  key_points: string[];
}

const ComplianceChecker: React.FC<ComplianceCheckerProps> = ({ onCheckComplete }) => {
  const [fileList, setFileList] = useState<UploadFile[]>([]);
  // const [uploadedManualId, setUploadedManualId] = useState<string | null>(null);
  const [checking, setChecking] = useState(false);
  const [progress, setProgress] = useState(0);
  const [regulations, setRegulations] = useState<RegulationInfo[]>([]);
  const [selectedRegulations, setSelectedRegulations] = useState<string[]>([]);
  const [result, setResult] = useState<ComplianceResult | null>(null);
  const [showDetailModal, setShowDetailModal] = useState(false);
  const [selectedIssue, setSelectedIssue] = useState<ComplianceIssue | null>(null);
  const [startPage, setStartPage] = useState<number | undefined>(undefined);
  const [endPage, setEndPage] = useState<number | undefined>(undefined);

  useEffect(() => {
    loadRegulations();
  }, []);

  const loadRegulations = async () => {
    try {
      const response = await documentAPI.getRegulations();
      const list = (response as any)?.regulations || [];
      // 后端未提供 status/document_count 字段，这里的过滤会导致空列表
      // 展示全部返回的法规，供用户选择或默认全部
      setRegulations(list as RegulationInfo[]);
      // 默认选择全部法规
      setSelectedRegulations((list as RegulationInfo[]).map((reg: RegulationInfo) => reg.id));
    } catch (error) {
      console.error('加载法规列表失败:', error);
      message.error('无法加载法规列表，请确保已上传法规文档');
    }
  };

  const uploadProps: UploadProps = {
    name: 'file',
    multiple: false,
    fileList,
    beforeUpload: (file) => {
      // 检查文件类型
      const allowedTypes = [
        'application/pdf',
        'application/vnd.openxmlformats-officedocument.wordprocessingml.document',
        'text/plain'
      ];
      if (!allowedTypes.includes(file.type)) {
        message.error('支持PDF、Word (docx) 和TXT格式的文件');
        return false;
      }
      
      // 检查文件大小 (20MB)
      const isLt20M = file.size / 1024 / 1024 < 20;
      if (!isLt20M) {
        message.error('文件大小不能超过20MB');
        return false;
      }

      setFileList([file]);
      setResult(null); // 清除之前的结果
      return false; // 阻止自动上传
    },
    onRemove: () => {
      setFileList([]);
      setResult(null);
    },
    showUploadList: {
      showRemoveIcon: true,
      showPreviewIcon: false,
    },
  };

  const handleComplianceCheck = async () => {
    if (fileList.length === 0) {
      message.warning('请先选择要检查的文档');
      return;
    }

    const file = fileList[0];

    setChecking(true);
    setProgress(0);

    try {
      // 模拟检查进度
      const progressInterval = setInterval(() => {
        setProgress(prev => {
          if (prev >= 85) {
            clearInterval(progressInterval);
            return 85;
          }
          return prev + Math.random() * 15;
        });
      }, 500);

      // 1) 先上传说明书，获取 manual_id（使用现有手动上传接口）
      const manualFormData = new FormData();
      manualFormData.append('title', file.name);
      manualFormData.append('product_type', 'generic');
      manualFormData.append('manufacturer', 'unknown');
      manualFormData.append('file', file as any);

      const uploadRes = await documentAPI.uploadManual(manualFormData);
      const manualId: string = (uploadRes as any)?.data?.id;
      if (!manualId) {
        throw new Error('未获取到manual_id');
      }
      // setUploadedManualId(manualId);

      // 2) 调用真实合规检查接口（支持页码范围）
      const checkRes = await complianceAPI.check(
        manualId,
        selectedRegulations,
        { start: startPage, end: endPage }
      );

      clearInterval(progressInterval);
      setProgress(100);
      
      // 3) 将后端结果映射到UI展示结构
      const backendIssues = ((checkRes as any)?.issues || []).map((iss: any, idx: number) => ({
        id: String(idx + 1),
        type: iss.level === 'high' ? 'critical' : iss.level === 'medium' ? 'major' : 'minor',
        category: iss.category || '未分类',
        title: iss.description?.slice(0, 20) || '合规问题',
        description: iss.description || '',
        regulation_reference: iss.regulation_reference || '',
        suggestion: iss.suggestion || '',
        confidence: 0.8,
      }));

      const uiResult: ComplianceResult = {
        check_id: (checkRes as any)?.check_id || `check_${Date.now()}`,
        overall_score: Math.max(50, 100 - backendIssues.length * 10),
        status: ((checkRes as any)?.status as any) || 'completed',
        summary: (checkRes as any)?.summary || '检查完成。',
        processing_time: 0,
        document_info: {
          name: file.name,
          size_mb: Math.round(((file.size || 0) / 1024 / 1024) * 100) / 100,
          pages: 0,
        },
        issues: backendIssues as any,
        regulation_matches: selectedRegulations.map((regId) => {
          const regulation = regulations.find(r => r.id === regId);
          return {
            regulation_id: regId,
            regulation_title: regulation?.title || '未知法规',
            matched_sections: 0,
            relevance_score: 0.8,
            key_points: [],
          };
        }),
      };

      setResult(uiResult);
      message.success('合规检查完成！');
      
      if (onCheckComplete) {
        onCheckComplete();
      }
    } catch (error: any) {
      console.error('合规检查失败:', error);
      message.error(`检查失败: ${error.response?.data?.detail || error.message}`);
    } finally {
      setChecking(false);
    }
  };

  const getIssueIcon = (type: string) => {
    switch (type) {
      case 'critical':
        return <ExclamationCircleOutlined style={{ color: '#ff4d4f', fontSize: '16px' }} />;
      case 'major':
        return <ExclamationCircleOutlined style={{ color: '#fa8c16', fontSize: '16px' }} />;
      case 'minor':
        return <InfoCircleOutlined style={{ color: '#fadb14', fontSize: '16px' }} />;
      default:
        return <InfoCircleOutlined style={{ color: '#1890ff', fontSize: '16px' }} />;
    }
  };

  const getIssueColor = (type: string) => {
    switch (type) {
      case 'critical':
        return 'error';
      case 'major':
        return 'warning';
      case 'minor':
        return 'processing';
      default:
        return 'default';
    }
  };

  const getIssueTypeText = (type: string) => {
    switch (type) {
      case 'critical':
        return '严重问题';
      case 'major':
        return '重要问题';
      case 'minor':
        return '一般问题';
      default:
        return '建议优化';
    }
  };

  const handleExportReport = () => {
    message.info('报告导出功能开发中...');
  };

  const handleViewDetail = (issue: ComplianceIssue) => {
    setSelectedIssue(issue);
    setShowDetailModal(true);
  };

  const renderRegulationSelector = () => (
    <div>
      <Title level={5}>选择法规对象</Title>
      <Text type="secondary">不选择时默认使用全部法规</Text>
      <Select
        mode="multiple"
        allowClear
        style={{ width: '100%', marginTop: 8 }}
        placeholder="请选择要对照的法规"
        value={selectedRegulations}
        onChange={(vals) => setSelectedRegulations(vals)}
        options={regulations.map((r) => ({ label: r.title || r.id, value: r.id }))}
        maxTagCount="responsive"
      />
      {selectedRegulations.length === 0 && (
        <div style={{ marginTop: 8 }}>
          <Alert
            message={`未选择时将默认对所有已上传法规进行检查（当前 ${regulations.length} 个）`}
            type="info"
            showIcon
          />
        </div>
      )}
    </div>
  );

  const renderComplianceResult = () => {
    if (!result) return null;

    const criticalIssues = result.issues.filter(issue => issue.type === 'critical').length;
    const majorIssues = result.issues.filter(issue => issue.type === 'major').length;
    const minorIssues = result.issues.filter(issue => issue.type === 'minor').length;
    const infoIssues = result.issues.filter(issue => issue.type === 'info').length;

    return (
      <Card title="合规检查结果" style={{ marginTop: 24 }}>
        <Space direction="vertical" style={{ width: '100%' }} size="large">
          {/* 总体评分 */}
          <Row gutter={24}>
            <Col span={12}>
              <Card size="small">
                <Statistic
                  title="合规评分"
                  value={result.overall_score}
                  suffix="/100"
                  valueStyle={{ 
                    color: result.overall_score >= 80 ? '#3f8600' : result.overall_score >= 60 ? '#cf1322' : '#cf1322' 
                  }}
                />
                <Progress
                  percent={result.overall_score}
                  strokeColor={result.overall_score >= 80 ? '#52c41a' : result.overall_score >= 60 ? '#faad14' : '#ff4d4f'}
                  showInfo={false}
                  style={{ marginTop: 8 }}
                />
              </Card>
            </Col>
            <Col span={12}>
              <Card size="small">
                <Statistic
                  title="处理时间"
                  value={result.processing_time}
                  suffix="秒"
                  precision={1}
                />
                <div style={{ marginTop: 8 }}>
                  <Text type="secondary">
                    文档: {result.document_info.name} ({result.document_info.size_mb}MB, {result.document_info.pages}页)
                  </Text>
                </div>
              </Card>
            </Col>
          </Row>

          {/* 问题统计 */}
          <Row gutter={16}>
            <Col span={6}>
              <Statistic title="严重问题" value={criticalIssues} valueStyle={{ color: '#cf1322' }} />
            </Col>
            <Col span={6}>
              <Statistic title="重要问题" value={majorIssues} valueStyle={{ color: '#fa8c16' }} />
            </Col>
            <Col span={6}>
              <Statistic title="一般问题" value={minorIssues} valueStyle={{ color: '#fadb14' }} />
            </Col>
            <Col span={6}>
              <Statistic title="优化建议" value={infoIssues} valueStyle={{ color: '#1890ff' }} />
            </Col>
          </Row>

          {/* 检查摘要 */}
          <Alert
            message="检查摘要"
            description={result.summary}
            type={result.overall_score >= 80 ? 'success' : result.overall_score >= 60 ? 'warning' : 'error'}
            showIcon
          />

          {/* 问题列表 */}
          <div>
            <div style={{ display: 'flex', justifyContent: 'space-between', alignItems: 'center', marginBottom: 16 }}>
              <Title level={4}>问题详情</Title>
              <Button icon={<DownloadOutlined />} onClick={handleExportReport}>
                导出报告
              </Button>
            </div>
            
            <List
              itemLayout="vertical"
              dataSource={result.issues}
              renderItem={(issue) => (
                <List.Item
                  key={issue.id}
                  actions={[
                    <Button
                      type="link"
                      icon={<EyeOutlined />}
                      onClick={() => handleViewDetail(issue)}
                    >
                      查看详情
                    </Button>,
                  ]}
                >
                  <List.Item.Meta
                    avatar={getIssueIcon(issue.type)}
                    title={
                      <Space>
                        <Text strong>{issue.title}</Text>
                        <Tag color={getIssueColor(issue.type)}>
                          {getIssueTypeText(issue.type)}
                        </Tag>
                        <Tag color="blue">{issue.category}</Tag>
                        {issue.page_number && (
                          <Tag color="green">第{issue.page_number}页</Tag>
                        )}
                        <Tag color="orange">置信度: {Math.round(issue.confidence * 100)}%</Tag>
                      </Space>
                    }
                    description={
                      <div>
                        <Text>{issue.description}</Text>
                        <br />
                        <Text type="secondary" style={{ fontSize: '12px' }}>
                          法规依据: {issue.regulation_reference}
                        </Text>
                      </div>
                    }
                  />
                  <div style={{ marginLeft: 40 }}>
                    <Text type="secondary">
                      <strong>改进建议：</strong>{issue.suggestion}
                    </Text>
                  </div>
                </List.Item>
              )}
            />
          </div>

          {/* 法规匹配情况 */}
          <div>
            <Title level={4}>法规匹配分析</Title>
            <List
              size="small"
              dataSource={result.regulation_matches}
              renderItem={(match) => (
                <List.Item>
                  <List.Item.Meta
                    title={match.regulation_title}
                    description={
                      <Space direction="vertical" size="small">
                        <div>
                          <Text>匹配章节: {match.matched_sections}个</Text>
                          <Divider type="vertical" />
                          <Text>相关度: {Math.round(match.relevance_score * 100)}%</Text>
                        </div>
                        <div>
                          关键检查点: {match.key_points.join('、')}
                        </div>
                      </Space>
                    }
                  />
                </List.Item>
              )}
            />
          </div>
        </Space>
      </Card>
    );
  };

  return (
    <div>
      <Card title="合规检查" style={{ marginBottom: 24 }}>
        <Space direction="vertical" style={{ width: '100%' }} size="large">
          {/* 选择法规对象 */}
          {renderRegulationSelector()}

          {/* 页码范围与文档上传 */}
          <div>
            <Title level={5}>上传待检查文档</Title>
            <Dragger {...uploadProps}>
              <p className="ant-upload-drag-icon">
                <InboxOutlined />
              </p>
              <p className="ant-upload-text">点击或拖拽文件到此区域上传</p>
              <p className="ant-upload-hint">
                支持PDF、Word (.docx) 和TXT格式，文件大小不超过20MB
              </p>
            </Dragger>
            <div style={{ marginTop: 16 }}>
              <Title level={5}>按页检查（可选）</Title>
              <Text type="secondary">可指定开始页与结束页，未填写则检查全文</Text>
              <Row gutter={16} style={{ marginTop: 8 }}>
                <Col>
                  <Space>
                    <Text>开始页</Text>
                    <InputNumber min={1} value={startPage} onChange={(v) => setStartPage(v || undefined)} />
                  </Space>
                </Col>
                <Col>
                  <Space>
                    <Text>结束页</Text>
                    <InputNumber min={1} value={endPage} onChange={(v) => setEndPage(v || undefined)} />
                  </Space>
                </Col>
              </Row>
            </div>
          </div>

          {/* 检查进度 */}
          {checking && (
            <div>
              <Title level={5}>检查进度</Title>
              <Progress percent={Math.round(progress)} status="active" />
              <Text type="secondary" style={{ marginTop: 8, display: 'block' }}>
                {`正在分析文档内容并与${(selectedRegulations.length || regulations.length)}个法规标准进行对比...`}
              </Text>
            </div>
          )}

          {/* 开始检查按钮 */}
          <Button
            type="primary"
            size="large"
            loading={checking}
            onClick={handleComplianceCheck}
            disabled={fileList.length === 0}
            icon={<SearchOutlined />}
            style={{ width: '100%' }}
          >
            {checking ? '检查中...' : '开始合规检查'}
          </Button>
        </Space>
      </Card>

      {/* 检查结果 */}
      {renderComplianceResult()}

      {/* 问题详情弹窗 */}
      <Modal
        title="问题详情"
        open={showDetailModal}
        onCancel={() => setShowDetailModal(false)}
        footer={[
          <Button key="close" onClick={() => setShowDetailModal(false)}>
            关闭
          </Button>,
        ]}
        width={600}
      >
        {selectedIssue && (
          <Space direction="vertical" style={{ width: '100%' }} size="middle">
            <div>
              <Title level={4}>
                {getIssueIcon(selectedIssue.type)} {selectedIssue.title}
              </Title>
              <Space>
                <Tag color={getIssueColor(selectedIssue.type)}>
                  {getIssueTypeText(selectedIssue.type)}
                </Tag>
                <Tag color="blue">{selectedIssue.category}</Tag>
                {selectedIssue.page_number && (
                  <Tag color="green">第{selectedIssue.page_number}页</Tag>
                )}
              </Space>
            </div>
            
            <div>
              <Text strong>问题描述：</Text>
              <br />
              <Text>{selectedIssue.description}</Text>
            </div>
            
            <div>
              <Text strong>法规依据：</Text>
              <br />
              <Text>{selectedIssue.regulation_reference}</Text>
            </div>
            
            <div>
              <Text strong>改进建议：</Text>
              <br />
              <Text>{selectedIssue.suggestion}</Text>
            </div>
            
            <div>
              <Text strong>置信度：</Text>
              <Progress
                percent={Math.round(selectedIssue.confidence * 100)}
                size="small"
                strokeColor="#1890ff"
              />
            </div>
          </Space>
        )}
      </Modal>

      <Card title="使用说明" size="small" style={{ marginTop: 16 }}>
        <Space direction="vertical">
          <Text>
            <strong>合规检查：</strong>上传需要检查的产品文档，系统将自动与已建立的法规标准进行对比分析
          </Text>
          <Text>
            <strong>检查流程：</strong>
          </Text>
          <ol style={{ marginLeft: '20px', marginTop: '8px' }}>
            <li>上传待检查的文档（PDF/Word/TXT格式）</li>
            <li>点击"开始合规检查"进行智能分析</li>
            <li>查看详细的检查结果和改进建议</li>
          </ol>
          <Text type="secondary">
            系统将基于AI技术进行智能分析，识别合规问题并提供专业的改进建议
          </Text>
        </Space>
      </Card>
    </div>
  );
};

export default ComplianceChecker;