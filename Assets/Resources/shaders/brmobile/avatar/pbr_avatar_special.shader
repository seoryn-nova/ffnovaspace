Shader "BRMobile/Avatar/PBR_Avatar_Special" {
	Properties {
		_MainTex ("Albedo", 2D) = "white" {}
		_MetallicGlossEmission ("Metallic (R:Metallic, G:Glossiness, B:Occlusion|Emission)", 2D) = "black" {}
		[MaterialToggle(SECOND_UV_ON)] _SecondUV ("Use UMA UV2", Float) = 0
		_BumpMap ("Normal Map", 2D) = "bump" {}
		[NoScaleOffset] _Cubemap ("Cubemap Mipmap 0", Cube) = "black" {}
		[NoScaleOffset] _CubemapLow ("Cubemap Mipmap 4", Cube) = "black" {}
		_Ambient ("Ambient", Vector) = (0.53,0.5,0.43,1)
		_SHIntensity ("SH Intensity", Float) = 0.12
		_LightIntensity ("LightIntensity", Range(0, 5)) = 1.5
		_VFXTex ("VFXTex", 2D) = "black" {}
		_VFXColorTex ("VFXTexColor", Vector) = (0.5,0.5,0.5,1)
		[MaterialToggle] _VFXRGBAlpha ("VFXRGB/Alpha", Float) = 0
		_VFXUVAnimtex ("VFXUVanim+Instensity+0", Vector) = (0,0,1,0)
		_VFXDisTex ("VFXDisTex", 2D) = "white" {}
		_VFXUVAnimdistex ("VFXDisUVanim+power+0", Vector) = (0,0,0.1,0)
		_VFXMask ("VFXMask", 2D) = "white" {}
	}
	//DummyShaderTextExporter
	SubShader{
		Tags { "RenderType"="Opaque" }
		LOD 200

		Pass
		{
			HLSLPROGRAM
			#pragma vertex vert
			#pragma fragment frag

			float4x4 unity_ObjectToWorld;
			float4x4 unity_MatrixVP;
			float4 _MainTex_ST;

			struct Vertex_Stage_Input
			{
				float4 pos : POSITION;
				float2 uv : TEXCOORD0;
			};

			struct Vertex_Stage_Output
			{
				float2 uv : TEXCOORD0;
				float4 pos : SV_POSITION;
			};

			Vertex_Stage_Output vert(Vertex_Stage_Input input)
			{
				Vertex_Stage_Output output;
				output.uv = (input.uv.xy * _MainTex_ST.xy) + _MainTex_ST.zw;
				output.pos = mul(unity_MatrixVP, mul(unity_ObjectToWorld, input.pos));
				return output;
			}

			Texture2D<float4> _MainTex;
			SamplerState sampler_MainTex;

			struct Fragment_Stage_Input
			{
				float2 uv : TEXCOORD0;
			};

			float4 frag(Fragment_Stage_Input input) : SV_TARGET
			{
				return _MainTex.Sample(sampler_MainTex, input.uv.xy);
			}

			ENDHLSL
		}
	}
}