import React, { useState, useEffect } from 'react';
import {
  Card,
  Upload,
  Select,
  Button,
  message,
  Space,
  Progress,
  Typography,
  Form,
  Input,
  DatePicker,
  List,
  Tag,
  Modal,
  Tooltip,
} from 'antd';
import {
  InboxOutlined,
  UploadOutlined,
  FileTextOutlined,
  DeleteOutlined,
} from '@ant-design/icons';
import type { UploadProps, UploadFile } from 'antd';
import { documentAPI } from '../services/api';
import dayjs from 'dayjs';

const { Dragger } = Upload;
const { Option } = Select;
const { Title, Text } = Typography;
const { TextArea } = Input;

interface RegulationUploadProps {
  onUploadSuccess?: () => void;
}

interface RegulationInfo {
  id: string;
  title: string;
  category: string;
  source: string;
  effective_date: string;
  created_at: string;
  document_count: number;
  status: 'active' | 'inactive';
}

const RegulationUpload: React.FC<RegulationUploadProps> = ({ onUploadSuccess }) => {
  const [form] = Form.useForm();
  const [fileList, setFileList] = useState<UploadFile[]>([]);
  const [uploading, setUploading] = useState(false);
  const [uploadProgress, setUploadProgress] = useState(0);
  const [regulations, setRegulations] = useState<RegulationInfo[]>([]);
  const [selectedRegulation, setSelectedRegulation] = useState<string>('');
  const [showNewRegulationForm, setShowNewRegulationForm] = useState(false);
  const [duplicateFiles, setDuplicateFiles] = useState<Set<string>>(new Set());

  // 法规分类选项
  const regulationCategories = [
    '产品安全法规',
    '质量标准',
    '环保法规',
    '行业标准',
    '认证要求',
    '标签法规',
    '进出口法规',
    '其他',
  ];

  // 法规来源选项
  const regulationSources = [
    '国家标准（GB）',
    '行业标准（YB/QB等）',
    '地方标准',
    '企业标准',
    '国际标准（ISO/IEC）',
    '欧盟标准（EN）',
    '美国标准（ANSI/ASTM）',
    '其他国际标准',
  ];

  useEffect(() => {
    loadRegulations();
  }, []);

  const loadRegulations = async () => {
    try {
      const response = await documentAPI.getRegulations();
      setRegulations((response as any)?.regulations || []);
    } catch (error) {
      console.error('加载法规列表失败:', error);
    }
  };

  const uploadProps: UploadProps = {
    name: 'file',
    multiple: false,
    fileList,
    beforeUpload: (file) => {
      // 只允许PDF文件
      if (file.type !== 'application/pdf') {
        message.error('只支持PDF文件格式');
        return false;
      }
      
      // 检查文件大小 (50MB)
      const isLt50M = file.size / 1024 / 1024 < 50;
      if (!isLt50M) {
        message.error('文件大小不能超过50MB');
        return false;
      }

      setFileList([file]);
      return false; // 阻止自动上传
    },
    onRemove: () => {
      setFileList([]);
    },
    showUploadList: {
      showRemoveIcon: true,
      showPreviewIcon: false,
    },
  };

  const checkDuplicateFile = (fileName: string): boolean => {
    return duplicateFiles.has(fileName);
  };

  const handleDirectUpload = async () => {
    if (fileList.length === 0) {
      message.warning('请先选择PDF文件');
      return;
    }

    if (!selectedRegulation && !showNewRegulationForm) {
      message.warning('请选择法规或创建新法规');
      return;
    }

    const file = fileList[0];
    
    // 检查是否为重复文件
    if (checkDuplicateFile(file.name)) {
      message.info(`文件 "${file.name}" 已经上传过，跳过上传`);
      return;
    }

    const formData = new FormData();
    formData.append('file', file as any);
    
    let regulationId = selectedRegulation;
    if (showNewRegulationForm) {
      // 如果是新法规，使用表单数据创建临时ID并传递法规信息
      const values = form.getFieldsValue();
      regulationId = `temp_${Date.now()}`;
      
      // 验证必需字段
      if (!values.title?.trim()) {
        message.error('请填写法规标题');
        return;
      }
      if (!values.category?.trim()) {
        message.error('请选择法规分类');
        return;
      }
      
      // 添加新法规信息到表单数据
      formData.append('title', values.title.trim());
      formData.append('category', values.category.trim());
      if (values.source?.trim()) {
        formData.append('source', values.source.trim());
      }
    }
    
    formData.append('regulation_id', regulationId);
    formData.append('replace_existing', 'true');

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

      await documentAPI.uploadRegulationDocument(formData);
      
      clearInterval(progressInterval);
      setUploadProgress(100);
      
      message.success('法规文档上传成功！');
      
      // 记录已上传的文件
      setDuplicateFiles(prev => {
        const newSet = new Set(prev);
        newSet.add(file.name);
        return newSet;
      });
      
      // 重置表单和状态
      setFileList([]);
      setUploadProgress(0);
      form.resetFields();
      setShowNewRegulationForm(false);
      setSelectedRegulation('');
      
      // 刷新法规列表
      await loadRegulations();
      
      if (onUploadSuccess) {
        onUploadSuccess();
      }
    } catch (error: any) {
      console.error('上传失败:', error);
      message.error(`上传失败: ${error.response?.data?.detail || error.message}`);
    } finally {
      setUploading(false);
    }
  };


  const handleDeleteRegulation = async (regulationId: string) => {
    Modal.confirm({
      title: '确认删除',
      content: '删除法规将同时删除其关联的所有文档，此操作不可撤销。确认删除吗？',
      okText: '确认删除',
      cancelText: '取消',
      okType: 'danger',
      onOk: async () => {
        try {
          await documentAPI.deleteRegulation(regulationId);
          message.success('法规删除成功');
          await loadRegulations();
        } catch (error: any) {
          console.error('删除法规失败:', error);
          message.error(`删除失败: ${error.response?.data?.detail || error.message}`);
        }
      },
    });
  };


  return (
    <div>
      <Card title="法规文档上传" style={{ marginBottom: 24 }}>
        <Space direction="vertical" style={{ width: '100%' }} size="large">
          {/* 法规选择或创建 */}
          <div>
            <Title level={5}>选择法规</Title>
            <Space direction="vertical" style={{ width: '100%' }}>
              <Select
                style={{ width: '100%' }}
                value={selectedRegulation}
                onChange={setSelectedRegulation}
                placeholder="选择已有法规或创建新法规"
                disabled={showNewRegulationForm}
              >
                {regulations.map(reg => (
                  <Option key={reg.id} value={reg.id}>
                    <div style={{ display: 'flex', justifyContent: 'space-between', alignItems: 'center' }}>
                      <span>{reg.title}</span>
                      <Tag color={reg.status === 'active' ? 'green' : 'default'}>
                        {reg.document_count}个文档
                      </Tag>
                    </div>
                  </Option>
                ))}
              </Select>
              
              <Button
                type={showNewRegulationForm ? 'default' : 'dashed'}
                onClick={() => {
                  setShowNewRegulationForm(!showNewRegulationForm);
                  if (showNewRegulationForm) {
                    form.resetFields();
                  } else {
                    setSelectedRegulation('');
                  }
                }}
                style={{ width: '100%' }}
              >
                {showNewRegulationForm ? '取消创建新法规' : '+ 创建新法规'}
              </Button>
            </Space>
          </div>

          {/* 新法规表单 */}
          {showNewRegulationForm && (
            <Card size="small" title="新法规信息">
              <Form form={form} layout="vertical">
                <Form.Item
                  name="title"
                  label="法规标题"
                  rules={[{ required: true, message: '请输入法规标题' }]}
                >
                  <Input placeholder="例如：产品安全法规 GB 4806.1-2016" />
                </Form.Item>

                <Form.Item
                  name="category"
                  label="法规分类"
                  rules={[{ required: true, message: '请选择法规分类' }]}
                >
                  <Select placeholder="选择法规分类">
                    {regulationCategories.map(category => (
                      <Option key={category} value={category}>{category}</Option>
                    ))}
                  </Select>
                </Form.Item>

                <Form.Item
                  name="source"
                  label="法规来源"
                  rules={[{ required: true, message: '请选择法规来源' }]}
                >
                  <Select placeholder="选择法规来源">
                    {regulationSources.map(source => (
                      <Option key={source} value={source}>{source}</Option>
                    ))}
                  </Select>
                </Form.Item>

                <Form.Item
                  name="effective_date"
                  label="生效日期"
                >
                  <DatePicker style={{ width: '100%' }} />
                </Form.Item>

                <Form.Item
                  name="description"
                  label="法规描述"
                >
                  <TextArea rows={3} placeholder="简要描述该法规的主要内容和适用范围" />
                </Form.Item>
              </Form>
            </Card>
          )}

          {/* 文件上传 */}
          <div>
            <Title level={5}>上传PDF文档</Title>
            <Dragger {...uploadProps}>
              <p className="ant-upload-drag-icon">
                <InboxOutlined />
              </p>
              <p className="ant-upload-text">点击或拖拽PDF文件到此区域</p>
              <p className="ant-upload-hint">
                支持PDF格式，文件大小不超过50MB
              </p>
            </Dragger>
          </div>


          {/* 上传进度 */}
          {uploading && (
            <div>
              <Title level={5}>上传进度</Title>
              <Progress percent={uploadProgress} status="active" />
              <Text type="secondary" style={{ marginTop: 8, display: 'block' }}>
                正在处理PDF文档并生成向量表示，请稍候...
              </Text>
            </div>
          )}

          {/* 操作按钮 */}
          <Space style={{ width: '100%' }}>
            <Button
              type="primary"
              onClick={handleDirectUpload}
              disabled={fileList.length === 0 || (!selectedRegulation && !showNewRegulationForm)}
              loading={uploading}
              icon={<UploadOutlined />}
              style={{ width: '100%' }}
              size="large"
            >
              {uploading ? `上传中... ${uploadProgress}%` : '上传法规文档'}
            </Button>
          </Space>
        </Space>
      </Card>

      {/* 已有法规列表 */}
      <Card title="法规管理" size="small">
        <List
          itemLayout="horizontal"
          dataSource={regulations}
          renderItem={(regulation) => (
            <List.Item
              actions={[
                <Tooltip title="删除法规">
                  <Button
                    type="text"
                    danger
                    icon={<DeleteOutlined />}
                    onClick={() => handleDeleteRegulation(regulation.id)}
                  />
                </Tooltip>,
              ]}
            >
              <List.Item.Meta
                avatar={<FileTextOutlined style={{ fontSize: '20px', color: '#1890ff' }} />}
                title={
                  <Space>
                    <Text strong>{regulation.title}</Text>
                    <Tag color="blue">{regulation.category}</Tag>
                    <Tag color={regulation.status === 'active' ? 'green' : 'default'}>
                      {regulation.document_count}个文档
                    </Tag>
                  </Space>
                }
                description={
                  <Space direction="vertical" size="small">
                    <Text type="secondary">来源: {regulation.source}</Text>
                    <Text type="secondary">
                      生效日期: {regulation.effective_date || '未设置'}
                    </Text>
                    <Text type="secondary">
                      创建时间: {dayjs(regulation.created_at).format('YYYY-MM-DD HH:mm')}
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
            <strong>法规文档：</strong>用作合规检查的标准和依据，包含具体的法律法规条文、技术标准等
          </Text>
          <Text>
            <strong>上传流程：</strong>
          </Text>
          <ol style={{ marginLeft: '20px', marginTop: '8px' }}>
            <li>选择已有法规或创建新法规</li>
            <li>上传PDF格式的法规文档</li>
            <li>验证文档是否可以正常处理</li>
            <li>确认上传，系统将自动进行文本提取和向量化处理</li>
          </ol>
          <Text type="secondary">
            上传完成后，法规文档将作为合规检查的标准，可在"合规检查"模块中使用
          </Text>
        </Space>
      </Card>
    </div>
  );
};

export default RegulationUpload;
