import React, { useState, useEffect } from 'react';
import { Card, Upload, Button, message, Space, Progress, Typography, Form, Input, Select, Alert, List, Tag, Modal } from 'antd';
import { InboxOutlined, UploadOutlined, FileTextOutlined, DeleteOutlined, CheckCircleOutlined } from '@ant-design/icons';
import type { UploadProps, UploadFile } from 'antd';
import { documentAPI } from '../services/api';

const { Dragger } = Upload;
const { Option } = Select;
const { Title, Text } = Typography;
const { TextArea } = Input;

interface DocumentUploadProps {
  onUploadSuccess?: () => void;
}

interface ManualInfo {
  id: string;
  title: string;
  filename: string;
  file_size: number;
  created_at: string;
  status: 'processing' | 'completed' | 'error';
}

const DocumentUpload: React.FC<DocumentUploadProps> = ({ onUploadSuccess }) => {
  const [form] = Form.useForm();
  const [fileList, setFileList] = useState<UploadFile[]>([]);
  const [uploading, setUploading] = useState(false);
  const [uploadProgress, setUploadProgress] = useState(0);
  const [manuals, setManuals] = useState<ManualInfo[]>([]);
  const [showManualForm, setShowManualForm] = useState(false);
  const [validationResult, setValidationResult] = useState<any>(null);
  const [validating, setValidating] = useState(false);

  // 产品类型选项
  const productTypes = [
    '电子产品',
    '食品饮料',
    '化妆品',
    '医疗器械',
    '玩具用品',
    '服装纺织',
    '家居用品',
    '汽车配件',
    '化工产品',
    '其他',
  ];

  useEffect(() => {
    loadManuals();
  }, []);

  const loadManuals = async () => {
    try {
      const response = await documentAPI.getManuals();
      setManuals(response.data || []);
    } catch (error) {
      console.error('加载产品说明书列表失败:', error);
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
        'text/plain',
        'application/msword'
      ];
      if (!allowedTypes.includes(file.type)) {
        message.error('只支持 PDF、Word (doc/docx) 和 TXT 格式的文件');
        return false;
      }
      
      // 检查文件大小 (20MB)
      const isLt20M = file.size / 1024 / 1024 < 20;
      if (!isLt20M) {
        message.error('文件大小不能超过 20MB');
        return false;
      }

      setFileList([file]);
      setValidationResult(null);
      return false; // 阻止自动上传
    },
    onRemove: () => {
      setFileList([]);
      setValidationResult(null);
    },
    showUploadList: {
      showRemoveIcon: true,
      showPreviewIcon: false,
    },
  };

  const handleValidateDocument = async () => {
    if (fileList.length === 0) {
      message.warning('请先选择文件');
      return;
    }

    if (!showManualForm) {
      message.warning('请填写产品信息');
      return;
    }

    const file = fileList[0];
    const formData = new FormData();
    formData.append('file', file as any);

    setValidating(true);
    try {
      const response = await documentAPI.validateManualDocument(formData);
      setValidationResult(response);
      
      if (response.data?.valid) {
        message.success('文档验证通过，可以上传');
      } else {
        message.error(`文档验证失败: ${response.data?.error || '未知错误'}`);
      }
    } catch (error: any) {
      console.error('文档验证失败:', error);
      message.error(`验证失败: ${error.response?.data?.detail || error.message}`);
      setValidationResult({
        valid: false,
        error: error.response?.data?.detail || error.message,
        error_type: 'validation_error'
      });
    } finally {
      setValidating(false);
    }
  };

  const handleUpload = async () => {
    if (!validationResult?.valid) {
      message.warning('请先验证文档');
      return;
    }

    const file = fileList[0];
    const formData = new FormData();
    formData.append('file', file as any);

    try {
      const values = await form.validateFields();
      const manualInfo = {
        title: values.title,
        product_type: values.product_type,
        manufacturer: values.manufacturer,
        model: values.model,
        description: values.description,
      };

      // 添加产品信息到表单数据
      Object.keys(manualInfo).forEach(key => {
        formData.append(key, manualInfo[key as keyof typeof manualInfo] || '');
      });

    } catch (error: any) {
      console.error('表单验证失败:', error);
      message.error('请完整填写产品信息');
      return;
    }

    setUploading(true);
    setUploadProgress(0);

    try {
      // 模拟上传进度
      const progressInterval = setInterval(() => {
        setUploadProgress(prev => {
          if (prev >= 90) {
            clearInterval(progressInterval);
            return prev;
          }
          return prev + 10;
        });
      }, 300);

      const response = await documentAPI.uploadManual(formData);
      
      clearInterval(progressInterval);
      setUploadProgress(100);
      
      message.success('产品说明书上传成功！');
      
      // 重置表单和状态
      setFileList([]);
      setValidationResult(null);
      setUploadProgress(0);
      form.resetFields();
      setShowManualForm(false);
      
      // 刷新列表
      await loadManuals();
      
      if (onUploadSuccess) {
        onUploadSuccess();
      }
    } catch (error: any) {
      console.error('上传失败:', error);
      message.error(`上传失败: ${error.response?.data?.detail || error.message}`);
      setUploadProgress(0);
    } finally {
      setUploading(false);
    }
  };

  const handleDeleteManual = async (manualId: string) => {
    Modal.confirm({
      title: '确认删除',
      content: '删除产品说明书将同时删除其关联的检查记录，此操作不可撤销。确认删除吗？',
      okText: '确认删除',
      cancelText: '取消',
      okType: 'danger',
      onOk: async () => {
        try {
          await documentAPI.deleteManual(manualId);
          message.success('产品说明书删除成功');
          await loadManuals();
        } catch (error: any) {
          console.error('删除失败:', error);
          message.error(`删除失败: ${error.response?.data?.detail || error.message}`);
        }
      },
    });
  };

  const renderValidationResult = () => {
    if (!validationResult) return null;

    if (validationResult.valid) {
      return (
        <Alert
          message="文档验证通过"
          description={
            <div>
              <p>{validationResult.message}</p>
              <div style={{ marginTop: 8 }}>
                <Text type="secondary">预估处理信息：</Text>
                <ul style={{ margin: '4px 0', paddingLeft: '20px' }}>
                  <li>页数: {validationResult.processing_preview?.page_count}</li>
                  <li>预估Token数: {validationResult.processing_preview?.estimated_tokens?.toLocaleString()}</li>
                  <li>预估处理时间: {validationResult.processing_preview?.estimated_processing_time?.toFixed(1)}秒</li>
                </ul>
              </div>
            </div>
          }
          type="success"
          showIcon
          style={{ marginTop: 16 }}
        />
      );
    } else {
      return (
        <Alert
          message="文档验证失败"
          description={
            <div>
              <p>{validationResult.error}</p>
              {validationResult.file_info && (
                <div style={{ marginTop: 8 }}>
                  <Text type="secondary">文件信息：</Text>
                  <ul style={{ margin: '4px 0', paddingLeft: '20px' }}>
                    <li>文件名: {validationResult.file_info.name}</li>
                    <li>文件大小: {validationResult.file_info.size_mb}MB</li>
                  </ul>
                </div>
              )}
            </div>
          }
          type="error"
          showIcon
          style={{ marginTop: 16 }}
        />
      );
    }
  };

  return (
    <div>
      <Card title="产品说明书上传" style={{ marginBottom: 24 }}>
        <Space direction="vertical" style={{ width: '100%' }} size="large">
          {/* 产品信息表单 */}
          <div>
            <Title level={5}>产品信息</Title>
            <Button
              type={showManualForm ? 'default' : 'dashed'}
              onClick={() => {
                setShowManualForm(!showManualForm);
                if (showManualForm) {
                  form.resetFields();
                }
              }}
              style={{ width: '100%', marginBottom: showManualForm ? 16 : 0 }}
            >
              {showManualForm ? '收起产品信息表单' : '+ 填写产品信息'}
            </Button>
            
            {showManualForm && (
              <Card size="small">
                <Form form={form} layout="vertical">
                  <Form.Item
                    name="title"
                    label="产品名称"
                    rules={[{ required: true, message: '请输入产品名称' }]}
                  >
                    <Input placeholder="例如：智能手机用户手册" />
                  </Form.Item>

                  <Form.Item
                    name="product_type"
                    label="产品类型"
                    rules={[{ required: true, message: '请选择产品类型' }]}
                  >
                    <Select placeholder="选择产品类型">
                      {productTypes.map(type => (
                        <Option key={type} value={type}>{type}</Option>
                      ))}
                    </Select>
                  </Form.Item>

                  <Form.Item
                    name="manufacturer"
                    label="制造商"
                    rules={[{ required: true, message: '请输入制造商' }]}
                  >
                    <Input placeholder="例如：某某科技有限公司" />
                  </Form.Item>

                  <Form.Item
                    name="model"
                    label="产品型号"
                  >
                    <Input placeholder="例如：ABC-123" />
                  </Form.Item>

                  <Form.Item
                    name="description"
                    label="产品描述"
                  >
                    <TextArea rows={3} placeholder="简要描述产品的主要功能和特点" />
                  </Form.Item>
                </Form>
              </Card>
            )}
          </div>

          {/* 文件上传 */}
          <div>
            <Title level={5}>上传说明书文档</Title>
            <Dragger {...uploadProps}>
              <p className="ant-upload-drag-icon">
                <InboxOutlined />
              </p>
              <p className="ant-upload-text">点击或拖拽文件到此区域上传</p>
              <p className="ant-upload-hint">
                支持 PDF、Word (doc/docx) 和 TXT 格式，文件大小不超过 20MB
              </p>
            </Dragger>
          </div>

          {/* 验证结果 */}
          {renderValidationResult()}

          {/* 上传进度 */}
          {uploading && (
            <div>
              <Title level={5}>上传进度</Title>
              <Progress percent={uploadProgress} status="active" />
              <Text type="secondary" style={{ marginTop: 8, display: 'block' }}>
                正在处理文档并生成向量表示，请稍候...
              </Text>
            </div>
          )}

          {/* 操作按钮 */}
          <Space style={{ width: '100%' }}>
            <Button
              type="default"
              onClick={handleValidateDocument}
              disabled={fileList.length === 0 || !showManualForm}
              loading={validating}
              icon={<CheckCircleOutlined />}
              style={{ flex: 1 }}
            >
              {validating ? '验证中...' : '验证文档'}
            </Button>
            
            <Button
              type="primary"
              onClick={handleUpload}
              disabled={!validationResult?.valid}
              loading={uploading}
              icon={<UploadOutlined />}
              style={{ flex: 1 }}
            >
              {uploading ? '上传中...' : '上传产品说明书'}
            </Button>
          </Space>
        </Space>
      </Card>

      {/* 已上传的产品说明书列表 */}
      <Card title="产品说明书管理" size="small">
        <List
          itemLayout="horizontal"
          dataSource={manuals}
          renderItem={(manual) => (
            <List.Item
              actions={[
                <Button
                  type="text"
                  danger
                  icon={<DeleteOutlined />}
                  onClick={() => handleDeleteManual(manual.id)}
                >
                  删除
                </Button>,
              ]}
            >
              <List.Item.Meta
                avatar={<FileTextOutlined style={{ fontSize: '20px', color: '#52c41a' }} />}
                title={
                  <Space>
                    <Text strong>{manual.title}</Text>
                    <Tag color={
                      manual.status === 'completed' ? 'green' : 
                      manual.status === 'processing' ? 'blue' : 'red'
                    }>
                      {manual.status === 'completed' ? '已完成' : 
                       manual.status === 'processing' ? '处理中' : '错误'}
                    </Tag>
                  </Space>
                }
                description={
                  <Space direction="vertical" size="small">
                    <Text type="secondary">文件名: {manual.filename}</Text>
                    <Text type="secondary">
                      大小: {(manual.file_size / 1024 / 1024).toFixed(2)}MB
                    </Text>
                    <Text type="secondary">
                      创建时间: {new Date(manual.created_at).toLocaleString()}
                    </Text>
                  </Space>
                }
              />
            </List.Item>
          )}
        />
      </Card>

      <Card title="使用说明" size="small" style={{ marginTop: 16 }}>
        <Space direction="vertical">
          <Text>
            <strong>产品说明书：</strong>需要检查合规性的产品文档，包含产品规格、成分、使用说明等信息
          </Text>
          <Text>
            <strong>上传流程：</strong>
          </Text>
          <ol style={{ marginLeft: '20px', marginTop: '8px' }}>
            <li>填写产品基本信息</li>
            <li>上传产品说明书文档</li>
            <li>验证文档是否可以正常处理</li>
            <li>确认上传，系统将自动进行文本提取和向量化处理</li>
          </ol>
          <Text type="secondary">
            上传完成后，产品说明书将可在"合规检查"模块中选择进行法规合规性检查
          </Text>
        </Space>
      </Card>
    </div>
  );
};

export default DocumentUpload;
